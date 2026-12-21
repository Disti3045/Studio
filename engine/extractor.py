from __future__ import annotations

import inspect
import random
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from .models import (
    PageRecord,
    PageStatus,
    RunConfig,
    RunStatus,
    TelemetryEntry,
    VerificationState,
)
from .schemas import (
    EXTRACTION_JSON_SCHEMA,
    EXTRACTION_SYSTEM_PROMPT,
    SchemaValidationError,
    build_page_user_prompt,
    parse_and_validate_extraction,
    to_content_records,
)
from .pdf_ingest import extract_pdf_image_candidates, render_candidate_overlay_png
from .workspace import Workspace

CancelCheck = Callable[[], bool]
ProgressCallback = Callable[[int, int, int], None]  # (done_count, total_selected, global_page)
TelemetryCallback = Callable[[dict[str, Any]], None]

_CHECKPOINT_NAME = "extract"

_POST_EXTRACT_STATUSES = {
    PageStatus.EXTRACTED,
    PageStatus.VERIFIED,
    PageStatus.QA_FLAGGED,
    PageStatus.SYNTHESIZED,
}


@dataclass
class LLMRequest:
    system_prompt: str
    user_prompt: str
    image_paths: list[Path]
    response_json_schema: dict[str, Any]
    model_name: str
    media_resolution: str
    thinking_level: str
    page_refs: list[int]


@dataclass
class LLMResponse:
    text: str
    model_name: str
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    latency_ms: int = 0
    raw_metadata: dict[str, Any] = field(default_factory=dict)


class LLMClient(Protocol):
    def generate_json(self, request: LLMRequest) -> LLMResponse: ...


@dataclass
class RetryConfig:
    max_attempts: int = 4
    base_delay_seconds: float = 2.0
    max_delay_seconds: float = 45.0
    jitter_seconds: float = 0.5


def calculate_cost_usd(
    *,
    input_tokens: int,
    output_tokens: int,
    thinking_tokens: int,
    config: RunConfig,
    include_thinking_in_output_cost: bool = True,
) -> float:
    """Estimate USD cost using RunConfig rates; returns 0.0 in free_tier_mode."""
    if config.free_tier_mode:
        return 0.0
    billable_out = int(output_tokens) + (int(thinking_tokens) if include_thinking_in_output_cost else 0)
    cost = (int(input_tokens) / 1_000_000.0) * float(config.input_cost_per_1m_usd)
    cost += (billable_out / 1_000_000.0) * float(config.output_cost_per_1m_usd)
    return round(cost, 6)


def _is_retryable_exception(exc: Exception) -> bool:
    if isinstance(exc, SchemaValidationError):
        return True
    name = type(exc).__name__.lower()
    msg = str(exc).lower()
    transient_markers = (
        "429", "resource_exhausted", "rate limit", "quota",
        "500", "502", "503", "504", "unavailable",
        "deadline", "timeout", "connection", "reset",
    )
    return any(m in name or m in msg for m in transient_markers)


def _call_with_retries(
    fn: Callable[[], tuple[LLMResponse, Any]],
    *,
    retry: RetryConfig,
    is_cancelled: CancelCheck | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[LLMResponse, Any, int]:
    attempts = 0
    last_exc: Exception | None = None
    max_attempts = max(1, int(retry.max_attempts))

    while attempts < max_attempts:
        if is_cancelled is not None and is_cancelled():
            raise InterruptedError("Cancelled before LLM call")
        attempts += 1
        try:
            resp, parsed = fn()
            return resp, parsed, attempts
        except Exception as exc:
            last_exc = exc
            if attempts >= max_attempts or not _is_retryable_exception(exc):
                raise
            delay = min(retry.max_delay_seconds, retry.base_delay_seconds * (2 ** (attempts - 1)))
            if retry.jitter_seconds > 0:
                delay += random.uniform(0.0, retry.jitter_seconds)
            sleep_fn(delay)

    assert last_exc is not None
    raise last_exc


class GoogleGenAIClient:
    """Thin lazy adapter over the `google-genai` SDK.

    Reads model_name, media_resolution, and thinking_level from RunConfig / LLMRequest.
    Inspects SDK config fields dynamically for cross-version compatibility.
    """

    def __init__(self, api_key: str | None = None, *, client: Any | None = None) -> None:
        if client is not None:
            self._client = client
            from google.genai import types  # type: ignore[import-not-found]
            self._types = types
            return

        from google import genai  # type: ignore[import-not-found]
        from google.genai import types  # type: ignore[import-not-found]

        self._types = types
        self._client = genai.Client(api_key=api_key) if api_key else genai.Client()

    def _build_thinking_config(self, thinking_level: str) -> Any | None:
        if not thinking_level:
            return None
        tc_cls = getattr(self._types, "ThinkingConfig", None)
        if tc_cls is None:
            return None
        fields = getattr(tc_cls, "model_fields", {})
        if "thinking_level" in fields:
            return tc_cls(thinking_level=thinking_level)
        return None

    def _build_generate_config(self, request: LLMRequest) -> Any:
        cfg_cls = self._types.GenerateContentConfig
        fields = getattr(cfg_cls, "model_fields", {})
        kwargs: dict[str, Any] = {
            "system_instruction": request.system_prompt,
            "response_mime_type": "application/json",
            "temperature": 0.0,
        }
        if "response_json_schema" in fields:
            kwargs["response_json_schema"] = request.response_json_schema
        elif "response_schema" in fields:
            kwargs["response_schema"] = request.response_json_schema

        if request.media_resolution and "media_resolution" in fields:
            kwargs["media_resolution"] = request.media_resolution

        tc = self._build_thinking_config(request.thinking_level)
        if tc is not None and "thinking_config" in fields:
            kwargs["thinking_config"] = tc

        if not fields:
            sig = inspect.signature(cfg_cls)
            kwargs = {k: v for k, v in kwargs.items() if k in sig.parameters}
        return cfg_cls(**kwargs)

    def generate_json(self, request: LLMRequest) -> LLMResponse:
        if not request.model_name:
            raise ValueError("LLMRequest.model_name is empty; set RunConfig.model_name first.")

        contents: list[Any] = [request.user_prompt]
        for img_path in request.image_paths:
            mime = "image/png" if img_path.suffix.lower() == ".png" else "image/jpeg"
            contents.append(
                self._types.Part.from_bytes(data=img_path.read_bytes(), mime_type=mime)
            )

        config = self._build_generate_config(request)
        t0 = time.monotonic()
        response = self._client.models.generate_content(
            model=request.model_name,
            contents=contents,
            config=config,
        )
        latency_ms = int(round((time.monotonic() - t0) * 1000.0))

        usage = getattr(response, "usage_metadata", None)
        input_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
        output_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
        thinking_tokens = int(getattr(usage, "thoughts_token_count", 0) or 0)

        text = getattr(response, "text", None) or ""
        return LLMResponse(
            text=text,
            model_name=request.model_name,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            thinking_tokens=thinking_tokens,
            latency_ms=latency_ms,
        )


@dataclass
class ExtractResult:
    total_selected: int
    processed_pages: int = 0
    skipped_pages: int = 0
    failed_pages: list[int] = field(default_factory=list)
    records_written: int = 0
    records_superseded: int = 0
    warnings_count: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    cost_usd: float = 0.0
    cancelled: bool = False
    elapsed_seconds: float = 0.0


def _supersede_exclusive_page_records(ws: Workspace, global_page: int, extraction_pass: str) -> int:
    existing = ws.query_records(global_page=global_page)
    to_supersede = [
        rec
        for rec in existing
        if rec.extraction_pass == extraction_pass
        and rec.page_refs == [global_page]
        and rec.verification_state != VerificationState.SUPERSEDED
    ]
    if not to_supersede:
        return 0
    for rec in to_supersede:
        rec.verification_state = VerificationState.SUPERSEDED
        rec.checksum = rec.compute_expected_checksum()
    ws.upsert_records(to_supersede)
    return len(to_supersede)


def extract_pages(
    ws: Workspace,
    client: LLMClient,
    *,
    pages: list[int] | None = None,
    max_pages: int | None = None,
    force: bool = False,
    retry: RetryConfig | None = None,
    extraction_pass: str = "extract",
    include_thinking_in_output_cost: bool = True,
    fail_fast: bool = False,
    is_cancelled: CancelCheck | None = None,
    progress_callback: ProgressCallback | None = None,
    telemetry_callback: TelemetryCallback | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> ExtractResult:
    t0 = time.monotonic()
    retry_cfg = retry or RetryConfig()
    cfg = ws.manifest.config

    if pages is None:
        selected = list(ws.manifest.selected_pages)
    else:
        selected = sorted({int(p) for p in pages})
        for p in selected:
            if not (1 <= p <= ws.manifest.total_pages):
                raise ValueError(f"Requested page {p} outside [1, {ws.manifest.total_pages}]")

    if max_pages is not None:
        selected = selected[: max(0, int(max_pages))]

    ws.set_status(RunStatus.RUNNING, active_phase="extract")
    result = ExtractResult(total_selected=len(selected))

    for idx, global_page in enumerate(selected, start=1):
        if is_cancelled is not None and is_cancelled():
            result.cancelled = True
            ws.set_status(RunStatus.CANCELLED, active_phase="extract")
            break

        page_rec = ws.get_page(global_page)
        if page_rec is None or not page_rec.image_path:
            rec_obj = page_rec or PageRecord(global_page=global_page)
            rec_obj.status = PageStatus.FAILED
            rec_obj.last_error = "Missing rendered PNG; run pdf_ingest first."
            ws.upsert_page(rec_obj)
            result.failed_pages.append(global_page)
            if fail_fast:
                ws.set_status(RunStatus.FAILED, active_phase="extract")
                raise RuntimeError(f"Page {global_page} has no rendered image_path")
            if progress_callback is not None:
                progress_callback(idx, len(selected), global_page)
            continue

        if (not force) and page_rec.status in _POST_EXTRACT_STATUSES:
            result.skipped_pages += 1
            if progress_callback is not None:
                progress_callback(idx, len(selected), global_page)
            continue

        img_path = ws.resolve_relpath(page_rec.image_path)
        if not img_path.is_file():
            page_rec.status = PageStatus.FAILED
            page_rec.last_error = f"Rendered PNG missing on disk: {img_path}"
            ws.upsert_page(page_rec)
            result.failed_pages.append(global_page)
            if fail_fast:
                ws.set_status(RunStatus.FAILED, active_phase="extract")
                raise FileNotFoundError(str(img_path))
            if progress_callback is not None:
                progress_callback(idx, len(selected), global_page)
            continue

        native_text = ""
        if page_rec.text_path:
            txt_path = ws.resolve_relpath(page_rec.text_path)
            if txt_path.is_file():
                native_text = txt_path.read_text(encoding="utf-8")

        pdf_candidates_map = extract_pdf_image_candidates(Path(ws.manifest.source_pdf_path))
        page_candidates = pdf_candidates_map.get(global_page, [])
        candidate_bbox_map = {c.id: list(c.bbox) for c in page_candidates}
        candidate_prompt_items = [
            {"id": c.id, "bbox": list(c.bbox), "width_px": c.width_px, "height_px": c.height_px}
            for c in page_candidates
        ]
        overlay_path: Path | None = None
        req_image_paths = [img_path]
        if page_candidates:
            overlay_path = render_candidate_overlay_png(img_path, page_candidates)
            req_image_paths.append(overlay_path)

        user_prompt = build_page_user_prompt(
            global_page=global_page,
            total_pages=ws.manifest.total_pages,
            printed_page_label=page_rec.printed_page_label,
            native_text=native_text,
            default_locale=cfg.default_locale,
            image_candidates=candidate_prompt_items or None,
        )
        request = LLMRequest(
            system_prompt=EXTRACTION_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            image_paths=req_image_paths,
            response_json_schema=EXTRACTION_JSON_SCHEMA,
            model_name=cfg.model_name,
            media_resolution=cfg.media_resolution,
            thinking_level=cfg.thinking_level,
            page_refs=[global_page],
        )

        attempt_responses: list[LLMResponse] = []

        def _do_attempt() -> tuple[LLMResponse, Any]:
            resp = client.generate_json(request)
            attempt_responses.append(resp)
            parsed = parse_and_validate_extraction(
                resp.text,
                allowed_pages=[global_page],
                default_page=global_page,
                printed_page_label=page_rec.printed_page_label,
                image_candidates=candidate_bbox_map or None,
            )
            return resp, parsed

        try:
            try:
                resp, parsed, attempts_used = _call_with_retries(
                    _do_attempt,
                    retry=retry_cfg,
                    is_cancelled=is_cancelled,
                    sleep_fn=sleep_fn,
                )
            finally:
                if overlay_path is not None:
                    overlay_path.unlink(missing_ok=True)

            if force:
                result.records_superseded += _supersede_exclusive_page_records(
                    ws, global_page, extraction_pass
                )

            records = to_content_records(
                parsed, anchor_page=global_page, extraction_pass=extraction_pass
            )
            ws.upsert_records(records)

            page_rec.status = PageStatus.EXTRACTED
            page_rec.last_error = None
            ws.upsert_page(page_rec)

            ws.write_debug_json(
                f"extract_p{global_page:04d}",
                {
                    "global_page": global_page,
                    "printed_page_label": page_rec.printed_page_label,
                    "model_name": resp.model_name,
                    "attempts": attempts_used,
                    "warnings": parsed.warnings,
                    "page_language": parsed.page_language,
                    "slide_title": parsed.slide_title,
                    "page_summary": parsed.page_summary,
                    "is_blank_or_cover": parsed.is_blank_or_cover,
                    "record_ids": [r.id for r in records],
                    "raw_response_text": resp.text,
                },
            )

            for a_idx, a_resp in enumerate(attempt_responses, start=1):
                a_cost = calculate_cost_usd(
                    input_tokens=a_resp.input_tokens,
                    output_tokens=a_resp.output_tokens,
                    thinking_tokens=a_resp.thinking_tokens,
                    config=cfg,
                    include_thinking_in_output_cost=include_thinking_in_output_cost,
                )
                note = "ok" if a_idx == len(attempt_responses) else f"retry_attempt_{a_idx}"
                entry = TelemetryEntry(
                    phase="extract",
                    model_name=a_resp.model_name,
                    page_refs=[global_page],
                    input_tokens=a_resp.input_tokens,
                    output_tokens=a_resp.output_tokens,
                    thinking_tokens=a_resp.thinking_tokens,
                    cost_usd=a_cost,
                    free_tier_mode=cfg.free_tier_mode,
                    latency_ms=a_resp.latency_ms,
                    notes=note,
                )
                ws.record_telemetry(entry)
                result.input_tokens += a_resp.input_tokens
                result.output_tokens += a_resp.output_tokens
                result.thinking_tokens += a_resp.thinking_tokens
                result.cost_usd = round(result.cost_usd + a_cost, 6)

                if telemetry_callback is not None:
                    telemetry_callback(
                        entry.to_callback_dict(
                            state={
                                "phase": "extract",
                                "global_page": global_page,
                                "done": idx,
                                "total": len(selected),
                                "records_written": result.records_written + len(records),
                            }
                        )
                    )

            result.processed_pages += 1
            result.records_written += len(records)
            result.warnings_count += len(parsed.warnings)

        except InterruptedError:
            result.cancelled = True
            ws.set_status(RunStatus.CANCELLED, active_phase="extract")
            break
        except Exception as exc:
            for a_idx, a_resp in enumerate(attempt_responses, start=1):
                a_cost = calculate_cost_usd(
                    input_tokens=a_resp.input_tokens,
                    output_tokens=a_resp.output_tokens,
                    thinking_tokens=a_resp.thinking_tokens,
                    config=cfg,
                    include_thinking_in_output_cost=include_thinking_in_output_cost,
                )
                entry = TelemetryEntry(
                    phase="extract",
                    model_name=a_resp.model_name,
                    page_refs=[global_page],
                    input_tokens=a_resp.input_tokens,
                    output_tokens=a_resp.output_tokens,
                    thinking_tokens=a_resp.thinking_tokens,
                    cost_usd=a_cost,
                    free_tier_mode=cfg.free_tier_mode,
                    latency_ms=a_resp.latency_ms,
                    notes=f"failed_attempt_{a_idx}",
                )
                ws.record_telemetry(entry)
                result.input_tokens += a_resp.input_tokens
                result.output_tokens += a_resp.output_tokens
                result.thinking_tokens += a_resp.thinking_tokens
                result.cost_usd = round(result.cost_usd + a_cost, 6)

            page_rec.retry_count += max(1, len(attempt_responses))
            page_rec.status = PageStatus.FAILED
            page_rec.last_error = f"{type(exc).__name__}: {exc}"
            ws.upsert_page(page_rec)
            result.failed_pages.append(global_page)

            if fail_fast:
                ws.set_status(RunStatus.FAILED, active_phase="extract")
                raise

        if progress_callback is not None:
            progress_callback(idx, len(selected), global_page)

    result.elapsed_seconds = round(time.monotonic() - t0, 3)
    ws.set_checkpoint(
        _CHECKPOINT_NAME,
        {
            "total_selected": result.total_selected,
            "processed_pages": result.processed_pages,
            "skipped_pages": result.skipped_pages,
            "failed_pages": result.failed_pages,
            "records_written": result.records_written,
            "records_superseded": result.records_superseded,
            "warnings_count": result.warnings_count,
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
            "thinking_tokens": result.thinking_tokens,
            "cost_usd": result.cost_usd,
            "cancelled": result.cancelled,
            "elapsed_seconds": result.elapsed_seconds,
        },
    )
    return result
