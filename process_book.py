from __future__ import annotations

from dataclasses import dataclass
import getpass
import io
import json
import os
import re
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable

from google import genai
from google.genai import types
from pypdf import PdfReader, PdfWriter

# ==========================================
# CONFIGURATION DEFAULTS
# ==========================================
DEFAULT_MODEL = "gemini-4-hydrogen"
DEFAULT_THINKING_LEVEL = "medium"              # "low" | "medium" | "high" | "xhigh"
DEFAULT_MEDIA_RESOLUTION = "MEDIA_RESOLUTION_MEDIUM"
DEFAULT_REQUEST_TIMEOUT_MS = 600_000          # 10 min so xhigh reasoning never times out
MEDIA_RES_OPTIONS = [
    ("Low", "MEDIA_RESOLUTION_LOW"),
    ("Medium", "MEDIA_RESOLUTION_MEDIUM"),
    ("High", "MEDIA_RESOLUTION_HIGH"),
]

# Free tier: keep both at 0.0 (Dec 2026 paid Standard ref: 1.50 / 7.50)
INPUT_COST_PER_1M = 0.0
OUTPUT_COST_PER_1M = 0.0

DEFAULT_PROMPT = """Act as an elite tutor creating a high-yield, concise study guide.
Analyze every page in this PDF chunk—including all text, formulas, charts, tables, and diagrams.

OUTPUT LANGUAGE:
- ITALIAN ONLY. Every heading, explanation, table header, table cell, bullet point, figure description, and diagram label MUST be written in Italian, even when the source slides are in English (keep only standard technical acronyms such as WBS, RBS, EVM, CPI, SPI, PERT, CPM, SWOT, ETO in parentheses when useful).

STRICT FORMATTING RULES:
- Be concise and dense: eliminate fluff, filler words, and repetitive intros.
- Use clear Markdown hierarchy (##, ###), bullet points, and bold text for key terms.
- ALWAYS insert a blank line BEFORE and AFTER:
  - every Markdown table
  - every bulleted or numbered list
  - every display math block ($$...$$)
  - every ```mermaid code block
  - every > **[IMAGE NEEDED - ...]** callout
- Never indent top-level bullets by 4 or more spaces (only use 0 spaces for top-level `* ` items, 2 spaces for nested items).
- Never draw ASCII box tables using `+---+` or `| ... |` diagrams; convert structured comparisons and node templates into proper Markdown tables or ```mermaid blocks.

GRAPHS, DIAGRAMS & FIGURES:
1. For every chart, graph, or diagram, explain the axes, variables, key inflection points, and core takeaway.
2. If it is a flowchart, process, tree, or hierarchy, recreate it using a ```mermaid diagram block.
   STRICT MERMAID RULES:
   - Never put a space between a node ID and its opening bracket (`A["..."]`, NEVER `A ["..."]`).
   - ALWAYS wrap every node label in double quotes inside brackets: `ID["Testo label"]`.
   - ALWAYS give every subgraph a short alphanumeric ID and a quoted title: `subgraph S1 ["Titolo sezione"]`.
   - NEVER use LaTeX (`$...$`), `<b>` HTML tags, or unescaped double quotes inside Mermaid labels. Use `<br/>` only inside double quotes for line breaks.
   - Do not use currency `$` inside Mermaid node labels (write `EUR` or `USD` instead, e.g., `100.000 USD`).
3. If it is a data chart or complex visual that cannot be represented in text, insert a standalone callout separated by blank lines:

> **[IMAGE NEEDED - Page X: Breve descrizione in italiano della figura]**

Never put two `[IMAGE NEEDED]` callouts on the same line or adjacent lines without a blank line between them.

SECTION CONTINUITY:
Continue directly under `current_section` (provided in the context block at the end of this prompt) using `###` subsections, unless a clear new section title slide appears in these pages—in which case emit a single new `## <Titolo Sezione>` heading in Italian."""

_API_KEY_PATTERN = re.compile(r"AIza[0-9A-Za-z_\-]{20,}")
_FENCED_BLOCK_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})[^\n]*\n.*?^[ \t]{0,3}\1[ \t]*$", re.MULTILINE | re.DOTALL)
_SECTION_H2_RE = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.MULTILINE)
_RETRYABLE_MARKERS = (
    "429",
    "500",
    "502",
    "503",
    "504",
    "resource_exhausted",
    "rate limit",
    "unavailable",
    "deadline_exceeded",
    "timeout",
    "overloaded",
)

# Signature: (done_pages, effective_total_pages, chunk_idx, total_chunks, status_message)
ProgressCallback = Callable[[int, int, int, int, str], None]
# Signature: (telemetry_dict)
TelemetryCallback = Callable[[dict[str, Any]], None]


class ProcessCancelledError(Exception):
    """Raised when the user cancels PDF processing cleanly."""


@dataclass
class ProcessResult:
    md_path: Path
    progress_path: Path
    state: dict[str, Any]
    total_book_pages: int
    processed_pages_this_run: int
    skipped: bool
    last_chunk_telemetry: dict[str, Any] | None = None


def default_progress_state() -> dict[str, Any]:
    return {
        "last_processed_page": 0,
        "current_section": "",
        "api_usage": {
            "total_requests": 0,
            "total_input_tokens": 0,
            "total_output_tokens": 0,
            "total_thinking_tokens": 0,
            "estimated_cost_usd": 0.0,
        },
    }


def load_progress(progress_path: str | Path) -> dict[str, Any]:
    """Load progress.json safely, defaulting missing keys without wiping valid ledgers."""
    path = Path(progress_path)
    state = default_progress_state()
    if not path.is_file():
        return state

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(
            f"Could not read '{path.name}' (corrupted JSON). "
            f"Fix or reset it before running: {exc}"
        ) from None

    if not isinstance(raw, dict):
        raise ValueError(f"'{path.name}' must contain a JSON object.")

    last_page = int(raw.get("last_processed_page", 0) or 0)
    if last_page < 0:
        raise ValueError(f"'{path.name}' has a negative last_processed_page ({last_page}).")
    state["last_processed_page"] = last_page
    raw_section = raw.get("current_section", "")
    state["current_section"] = str(raw_section).strip() if isinstance(raw_section, str) else ""

    raw_usage = raw.get("api_usage")
    if isinstance(raw_usage, dict):
        usage = state["api_usage"]
        usage["total_requests"] = max(0, int(raw_usage.get("total_requests", 0) or 0))
        usage["total_input_tokens"] = max(0, int(raw_usage.get("total_input_tokens", 0) or 0))
        usage["total_output_tokens"] = max(0, int(raw_usage.get("total_output_tokens", 0) or 0))
        usage["total_thinking_tokens"] = max(0, int(raw_usage.get("total_thinking_tokens", 0) or 0))
        usage["estimated_cost_usd"] = round(
            max(0.0, float(raw_usage.get("estimated_cost_usd", 0.0) or 0.0)), 6
        )

    return state


def save_progress_atomic(progress_path: str | Path, state: dict[str, Any]) -> None:
    """Persist progress.json atomically via temp file + fsync + os.replace()."""
    path = Path(progress_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "last_processed_page": int(state["last_processed_page"]),
        "current_section": str(state.get("current_section", "") or "").strip(),
        "api_usage": {
            "total_requests": int(state["api_usage"]["total_requests"]),
            "total_input_tokens": int(state["api_usage"]["total_input_tokens"]),
            "total_output_tokens": int(state["api_usage"]["total_output_tokens"]),
            "total_thinking_tokens": int(state["api_usage"]["total_thinking_tokens"]),
            "estimated_cost_usd": round(float(state["api_usage"]["estimated_cost_usd"]), 6),
        },
    }

    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.stem}_", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(payload, tmp_file, indent=2)
            tmp_file.write("\n")
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def reset_progress_pages(progress_path: str | Path) -> dict[str, Any]:
    """Reset last_processed_page & current_section while preserving cumulative api_usage totals."""
    state = load_progress(progress_path)
    state["last_processed_page"] = 0
    state["current_section"] = ""
    save_progress_atomic(progress_path, state)
    return state


def reset_progress_all(progress_path: str | Path) -> dict[str, Any]:
    """Reset both page progress and cumulative api_usage totals."""
    state = default_progress_state()
    save_progress_atomic(progress_path, state)
    return state


def compute_chunk_cost_usd(
    input_tokens: int,
    output_tokens: int,
    thinking_tokens: int,
    input_cost_per_1m: float,
    output_cost_per_1m: float,
) -> float:
    """Compute exact chunk cost (thinking tokens billed at output rate)."""
    if input_cost_per_1m <= 0.0 and output_cost_per_1m <= 0.0:
        return 0.0
    in_rate = max(0.0, float(input_cost_per_1m))
    out_rate = max(0.0, float(output_cost_per_1m))
    return (
        (max(0, input_tokens) / 1_000_000.0) * in_rate
        + ((max(0, output_tokens) + max(0, thinking_tokens)) / 1_000_000.0) * out_rate
    )


def redact_secret(text: str, secret: str = "") -> str:
    """Scrub exact API key occurrences and Google API key patterns from messages."""
    cleaned = str(text)
    if secret and len(secret) >= 6:
        cleaned = cleaned.replace(secret, "[REDACTED_API_KEY]")
    return _API_KEY_PATTERN.sub("[REDACTED_API_KEY]", cleaned)


def _is_retryable(error: Exception) -> bool:
    msg = str(error).lower()
    return any(marker in msg for marker in _RETRYABLE_MARKERS)


def _wait_or_cancel(seconds: float, cancel_event: threading.Event | None) -> None:
    if seconds <= 0:
        if cancel_event is not None and cancel_event.is_set():
            raise ProcessCancelledError("Processing cancelled by user.")
        return
    if cancel_event is not None:
        if cancel_event.wait(seconds):
            raise ProcessCancelledError("Processing cancelled by user.")
    else:
        time.sleep(seconds)


def _extract_last_section_heading(md_text: str) -> str:
    """Return the last top-level '## ' heading in Markdown, ignoring fenced code blocks."""
    if not md_text:
        return ""
    stripped = _FENCED_BLOCK_RE.sub("", md_text)
    matches = _SECTION_H2_RE.findall(stripped)
    if not matches:
        return ""
    heading = matches[-1].strip()
    heading = re.sub(r"\s+#+$", "", heading).strip()
    return heading


def _build_prompt_payload(
    base_prompt: str,
    start_page_1based: int,
    end_page_1based: int,
    total_book_pages: int,
    current_section: str,
) -> str:
    """Inject page range and current_section cleanly into the Gemini prompt payload."""
    clean_sec = current_section.strip()
    sec_value = clean_sec if clean_sec else "NONE"
    rendered_prompt = base_prompt.replace("{current_section}", sec_value)
    if clean_sec:
        section_line = (
            f'current_section: "{clean_sec}" — continue directly under this section '
            f'(using ### subsections) unless a clear new section title slide appears in these pages.'
        )
    else:
        section_line = (
            'current_section: NONE — establish the first ## section heading in Italian from these pages.'
        )
    return (
        f"{rendered_prompt}\n\n"
        f"(Context: These are pages {start_page_1based} to {end_page_1based} "
        f"of a {total_book_pages}-page document.\n"
        f"{section_line})"
    )


def process_book(
    api_key: str,
    pdf_path: str | Path,
    prompt_text: str,
    output_md_path: str | Path,
    *,
    progress_path: str | Path | None = None,
    pages_per_chunk: int = 15,
    delay_seconds: float = 5.0,
    test_first_chunk_only: bool = True,
    model_name: str = DEFAULT_MODEL,
    thinking_level: str | None = DEFAULT_THINKING_LEVEL,
    media_resolution: str = DEFAULT_MEDIA_RESOLUTION,
    max_output_tokens: int = 65536,
    input_cost_per_1m: float = INPUT_COST_PER_1M,
    output_cost_per_1m: float = OUTPUT_COST_PER_1M,
    max_retries: int = 3,
    progress_callback: ProgressCallback | None = None,
    telemetry_callback: TelemetryCallback | None = None,
    cancel_event: threading.Event | None = None,
) -> ProcessResult:
    """Incrementally process a PDF via Gemini with persistent state & token telemetry."""
    src_path = Path(pdf_path)
    if not src_path.is_file():
        raise FileNotFoundError(f"Book PDF not found: {src_path}")

    if pages_per_chunk < 1:
        raise ValueError("Pages per chunk must be at least 1.")
    if delay_seconds < 0:
        raise ValueError("Delay between chunks cannot be negative.")
    if input_cost_per_1m < 0 or output_cost_per_1m < 0:
        raise ValueError("Cost rates per 1M tokens cannot be negative.")

    out_path = Path(output_md_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    prog_path = (
        Path(progress_path)
        if progress_path is not None
        else out_path.parent / f"{out_path.stem}_progress.json"
    )

    # 1. Inspect progress.json and PDF page count BEFORE touching genai.Client
    state = load_progress(prog_path)
    last_processed_page = int(state["last_processed_page"])
    current_section = str(state.get("current_section", "") or "").strip()
    if not current_section and last_processed_page > 0 and out_path.is_file():
        try:
            current_section = _extract_last_section_heading(out_path.read_text(encoding="utf-8"))
            state["current_section"] = current_section
        except OSError:
            pass

    with open(src_path, "rb") as pdf_file:
        reader = PdfReader(pdf_file)
        if reader.is_encrypted:
            raise ValueError(
                f"'{src_path.name}' is encrypted. Decrypt it before processing."
            )
        total_book_pages = len(reader.pages)
        if total_book_pages == 0:
            raise ValueError(f"'{src_path.name}' contains no pages.")

        if last_processed_page > total_book_pages:
            raise ValueError(
                f"Saved progress (page {last_processed_page}) exceeds '{src_path.name}' "
                f"({total_book_pages} pages). Click 'Reset Pages' (or set "
                f'"last_processed_page": 0 in {prog_path.name}) before running.'
            )

        if last_processed_page == total_book_pages:
            if progress_callback:
                progress_callback(
                    total_book_pages,
                    total_book_pages,
                    0,
                    0,
                    f"Already complete ({total_book_pages}/{total_book_pages} pages) — 0 tokens spent",
                )
            return ProcessResult(
                md_path=out_path,
                progress_path=prog_path,
                state=state,
                total_book_pages=total_book_pages,
                processed_pages_this_run=0,
                skipped=True,
            )

        # 2. Validate API key & prompt only when new pages remain
        clean_key = api_key.strip().strip('"').strip("'")
        if not clean_key or clean_key == "YOUR_GEMINI_API_KEY":
            raise ValueError("A valid Gemini API key is required.")

        clean_prompt = prompt_text.strip()
        if not clean_prompt:
            raise ValueError("The study guide prompt cannot be empty.")

        model = model_name.strip() or DEFAULT_MODEL
        chunks: list[tuple[int, int]] = [
            (start, min(start + pages_per_chunk, total_book_pages))
            for start in range(last_processed_page, total_book_pages, pages_per_chunk)
        ]
        if test_first_chunk_only:
            chunks = chunks[:1]

        total_chunks_remaining = len(chunks)
        effective_total_pages = chunks[-1][1]
        resumed_note = f"Resumed at p. {last_processed_page + 1} • " if last_processed_page > 0 else ""

        # 3. Non-destructive Markdown initialization (header written only for new/empty file)
        if not out_path.exists() or out_path.stat().st_size == 0:
            with open(out_path, "a", encoding="utf-8") as out_file:
                out_file.write("# Complete Study Guide\n\n")
                out_file.write(
                    f"<!-- Source: {src_path.name} | Total Pages at Init: {total_book_pages} | "
                    f"Model: {model} -->\n\n"
                )
                out_file.flush()
                os.fsync(out_file.fileno())

        client: genai.Client | None = None
        last_telemetry: dict[str, Any] | None = None
        processed_this_run = 0

        try:
            client = genai.Client(
                api_key=clean_key,
                http_options=types.HttpOptions(timeout=DEFAULT_REQUEST_TIMEOUT_MS),
            )
            resolved_media = (
                getattr(
                    types.MediaResolution,
                    media_resolution,
                    types.MediaResolution.MEDIA_RESOLUTION_MEDIUM,
                )
                if isinstance(media_resolution, str)
                else media_resolution
            )
            config_kwargs: dict[str, Any] = {
                "media_resolution": resolved_media,
                "max_output_tokens": max_output_tokens,
            }
            if thinking_level and thinking_level.lower() != "off":
                config_kwargs["thinking_config"] = types.ThinkingConfig(
                    thinking_level=thinking_level
                )
            gen_config = types.GenerateContentConfig(**config_kwargs)
            done_pages = last_processed_page


            for chunk_idx, (start_page, end_page) in enumerate(chunks, start=1):
                if cancel_event is not None and cancel_event.is_set():
                    raise ProcessCancelledError("Processing cancelled by user.")

                label = (
                    f"{resumed_note}Chunk {chunk_idx} (test) • Pages {start_page + 1}–{end_page} of {total_book_pages}"
                    if test_first_chunk_only
                    else f"{resumed_note}Chunk {chunk_idx} of {total_chunks_remaining} • "
                         f"Pages {start_page + 1}–{end_page} of {total_book_pages}"
                )
                if progress_callback:
                    progress_callback(
                        done_pages,
                        effective_total_pages,
                        chunk_idx,
                        total_chunks_remaining,
                        label,
                    )

                # Slice target pages into an in-memory mini-PDF
                writer = PdfWriter()
                pdf_buffer = io.BytesIO()
                try:
                    for page_num in range(start_page, end_page):
                        writer.add_page(reader.pages[page_num])
                    writer.write(pdf_buffer)
                    chunk_bytes = pdf_buffer.getvalue()
                finally:
                    pdf_buffer.close()
                    writer.close()

                prompt_payload = _build_prompt_payload(
                    clean_prompt,
                    start_page + 1,
                    end_page,
                    total_book_pages,
                    current_section,
                )

                response = None
                for attempt in range(max_retries + 1):
                    if cancel_event is not None and cancel_event.is_set():
                        raise ProcessCancelledError("Processing cancelled by user.")
                    try:
                        response = client.models.generate_content(
                            model=model,
                            contents=[
                                types.Part.from_bytes(
                                    data=chunk_bytes,
                                    mime_type="application/pdf",
                                ),
                                prompt_payload,
                            ],
                            config=gen_config,
                        )
                        break
                    except ProcessCancelledError:
                        raise
                    except Exception as exc:
                        safe_msg = redact_secret(str(exc), clean_key).replace("\n", " ")
                        if attempt < max_retries and _is_retryable(exc):
                            backoff = min(60.0, 4.0 * (2**attempt))
                            if progress_callback:
                                progress_callback(
                                    done_pages,
                                    effective_total_pages,
                                    chunk_idx,
                                    total_chunks_remaining,
                                    f"p.{start_page + 1}–{end_page} err: {safe_msg[:120]} "
                                    f"(retry {attempt + 1}/{max_retries} in {int(backoff)}s)",
                                )
                            _wait_or_cancel(backoff, cancel_event)
                            continue
                        raise RuntimeError(
                            f"Error on pages {start_page + 1}–{end_page}: {safe_msg}"
                        ) from None

                del chunk_bytes
                response_text = (getattr(response, "text", None) or "").strip()
                if not response_text:
                    response_text = (
                        f"> **[EMPTY RESPONSE - Pages {start_page + 1}–{end_page}: "
                        "Model returned no text.]**"
                    )

                # Extract native Gemini usage_metadata telemetry
                usage_meta = getattr(response, "usage_metadata", None)
                in_tok = max(0, int(getattr(usage_meta, "prompt_token_count", 0) or 0))
                out_tok = max(0, int(getattr(usage_meta, "candidates_token_count", 0) or 0))
                think_tok = max(0, int(getattr(usage_meta, "thoughts_token_count", 0) or 0))
                raw_chunk_cost = compute_chunk_cost_usd(
                    in_tok, out_tok, think_tok, input_cost_per_1m, output_cost_per_1m
                )

                # Non-destructive append + fsync BEFORE advancing progress.json
                with open(out_path, "a", encoding="utf-8") as out_file:
                    out_file.write(f"<!-- Pages {start_page + 1}–{end_page} -->\n\n")
                    out_file.write(response_text + "\n\n---\n\n")
                    out_file.flush()
                    os.fsync(out_file.fileno())

                # Update active section heading if the chunk introduced a new ## heading
                detected_section = _extract_last_section_heading(response_text)
                if detected_section:
                    current_section = detected_section
                state["current_section"] = current_section

                # Update cumulative ledger and write atomically
                state["last_processed_page"] = end_page
                usage = state["api_usage"]
                usage["total_requests"] += 1
                usage["total_input_tokens"] += in_tok
                usage["total_output_tokens"] += out_tok
                usage["total_thinking_tokens"] += think_tok
                usage["estimated_cost_usd"] = round(
                    float(usage["estimated_cost_usd"]) + raw_chunk_cost, 6
                )
                save_progress_atomic(prog_path, state)

                done_pages = end_page
                processed_this_run += (end_page - start_page)

                last_telemetry = {
                    "chunk_idx": chunk_idx,
                    "chunk_start": start_page + 1,
                    "chunk_end": end_page,
                    "chunk_input_tokens": in_tok,
                    "chunk_output_tokens": out_tok,
                    "chunk_thinking_tokens": think_tok,
                    "chunk_cost_usd": round(raw_chunk_cost, 6),
                    "free_tier_mode": (input_cost_per_1m == 0.0 and output_cost_per_1m == 0.0),
                    "state": {
                        "last_processed_page": state["last_processed_page"],
                        "current_section": state["current_section"],
                        "api_usage": dict(usage),
                    },
                }
                if telemetry_callback:
                    telemetry_callback(last_telemetry)

                if progress_callback:
                    progress_callback(
                        done_pages,
                        effective_total_pages,
                        chunk_idx,
                        total_chunks_remaining,
                        f"Saved pages {start_page + 1}–{end_page} of {total_book_pages}",
                    )

                if chunk_idx < total_chunks_remaining and delay_seconds > 0:
                    _wait_or_cancel(delay_seconds, cancel_event)

            return ProcessResult(
                md_path=out_path,
                progress_path=prog_path,
                state=state,
                total_book_pages=total_book_pages,
                processed_pages_this_run=processed_this_run,
                skipped=False,
                last_chunk_telemetry=last_telemetry,
            )

        except ProcessCancelledError:
            raise
        except (FileNotFoundError, ValueError, RuntimeError):
            raise
        except Exception as exc:
            raise RuntimeError(redact_secret(str(exc), clean_key)) from None
        finally:
            if client is not None and hasattr(client, "close"):
                try:
                    client.close()
                except Exception:
                    pass
            client = None
            clean_key = ""


def _cli_main() -> None:
    base = Path(__file__).resolve().parent
    pdf_path = base / "books" / "book.pdf"
    if not pdf_path.is_file():
        pdf_path = base / "book.pdf"

    prompt_path = base / "prompt.txt"
    prompt_text = (
        prompt_path.read_text(encoding="utf-8")
        if prompt_path.is_file()
        else DEFAULT_PROMPT
    )
    out_path = base / "output" / "final_study_guide.md"
    prog_path = base / "output" / "progress.json"

    # Check incremental state BEFORE prompting for API key
    try:
        existing_state = load_progress(prog_path)
    except ValueError as exc:
        print(f"State error: {exc}")
        return

    if pdf_path.is_file():
        with open(pdf_path, "rb") as fh:
            total_pages = len(PdfReader(fh).pages)
        if existing_state["last_processed_page"] == total_pages:
            print(
                f"Up to date ({total_pages}/{total_pages} pages in {prog_path.name}). "
                "Zero API calls made."
            )
            return
        if existing_state["last_processed_page"] > 0:
            print(
                f"Resuming '{pdf_path.name}' from page {existing_state['last_processed_page'] + 1} "
                f"of {total_pages}..."
            )

    api_key = getpass.getpass("Enter Gemini API Key (hidden, never saved): ").strip()
    if not api_key:
        print("No API key provided. Exiting.")
        return

    def _on_progress(done: int, total: int, _c: int, _tc: int, msg: str) -> None:
        pct = int((done / total) * 100) if total else 0
        print(f"[{pct:3d}%] {msg}")

    def _on_telemetry(t: dict[str, Any]) -> None:
        u = t["state"]["api_usage"]
        if t["free_tier_mode"]:
            c_cost = "free tier"
            t_cost = "free tier"
        else:
            c_cost = f"${t['chunk_cost_usd']:.6f}"
            t_cost = f"${u['estimated_cost_usd']:.6f}"
        print(
            f"  [Chunk {t['chunk_idx']:>2d} | p. {t['chunk_start']}–{t['chunk_end']}] "
            f"in: {t['chunk_input_tokens']:,} | out: {t['chunk_output_tokens']:,} | "
            f"think: {t['chunk_thinking_tokens']:,} | cost: {c_cost}"
        )
        print(
            f"  [Totals   | req: {u['total_requests']:<2d}] "
            f"in: {u['total_input_tokens']:,} | out: {u['total_output_tokens']:,} | "
            f"think: {u['total_thinking_tokens']:,} | total: {t_cost}"
        )

    try:
        res = process_book(
            api_key=api_key,
            pdf_path=pdf_path,
            prompt_text=prompt_text,
            output_md_path=out_path,
            progress_path=prog_path,
            progress_callback=_on_progress,
            telemetry_callback=_on_telemetry,
        )
        if res.skipped:
            print("\nAlready complete — 0 tokens spent.")
        else:
            print(f"\nDone! Study guide saved to: {res.md_path}")
            print(f"Usage ledger saved to:      {res.progress_path}")
    except Exception as exc:
        print(f"\nFailed: {redact_secret(str(exc), api_key)}")
    finally:
        api_key = ""


if __name__ == "__main__":
    _cli_main()
