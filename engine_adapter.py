from __future__ import annotations

import json
import shutil
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import QThread, Signal

from engine.extractor import GoogleGenAIClient, extract_pages
from engine.models import PageStatus, RunConfig, RunStatus, sha256_file, utc_now_iso
from engine.pdf_ingest import ingest_pdf, probe_pdf_info
from engine.synthesizer import synthesize_run
from engine.verifier import verify_run
from engine.workspace import Workspace
from process_book import redact_secret

DEFAULT_RENDER_DPI = 200

_POST_EXTRACT_STATUSES = {
    PageStatus.EXTRACTED,
    PageStatus.VERIFIED,
    PageStatus.QA_FLAGGED,
    PageStatus.SYNTHESIZED,
}


def normalize_thinking_level(raw: str | None) -> str:
    """Normalize GUI lowercase thinking strings to RunConfig format ('' disables ThinkingConfig)."""
    val = (raw or "").strip().upper()
    return "" if val in ("", "OFF", "NONE") else val


def _db_path(ws: Workspace) -> Path:
    return ws.db_path


def _save_manifest(ws: Workspace) -> None:
    """Persist manifest.json atomically via Workspace."""
    ws.save_manifest()


def _read_telemetry_summary(ws: Workspace) -> dict[str, Any]:
    """Read request count and cumulative token/cost totals from state.db (fallback: manifest.totals)."""
    t = ws.manifest.totals
    fallback = {
        "total_requests": 0,
        "total_input_tokens": int(t.get("input_tokens", 0)),
        "total_output_tokens": int(t.get("output_tokens", 0)),
        "total_thinking_tokens": int(t.get("thinking_tokens", 0)),
        "estimated_cost_usd": float(t.get("estimated_cost_usd", 0.0)),
    }
    db = _db_path(ws)
    if not db.is_file():
        return fallback

    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True, timeout=30.0)
        row = conn.execute(
            """
            SELECT COUNT(*),
                   COALESCE(SUM(input_tokens), 0),
                   COALESCE(SUM(output_tokens), 0),
                   COALESCE(SUM(thinking_tokens), 0),
                   COALESCE(SUM(cost_usd), 0.0)
            FROM telemetry
            """
        ).fetchone()
        if not row:
            return fallback
        return {
            "total_requests": int(row[0]),
            "total_input_tokens": int(row[1]),
            "total_output_tokens": int(row[2]),
            "total_thinking_tokens": int(row[3]),
            "estimated_cost_usd": float(row[4]),
        }
    except sqlite3.Error:
        return fallback
    finally:
        if conn is not None:
            conn.close()


@dataclass
class V2RunSnapshot:
    run_dir: Path | None
    total_pages: int
    extracted_pages: list[int]
    pending_pages: list[int]
    failed_pages: list[int]
    qa_flagged_count: int
    verified_count: int
    synthesized_count: int
    ui_state: dict[str, Any]
    pill_override: tuple[str, str] | None
    md_path: Path | None
    pdf_path: Path | None
    run_status: str = ""

    @property
    def extracted_count(self) -> int:
        return len(self.extracted_pages)


def empty_v2_snapshot(total_pages: int = 0) -> V2RunSnapshot:
    return V2RunSnapshot(
        run_dir=None,
        total_pages=total_pages,
        extracted_pages=[],
        pending_pages=list(range(1, total_pages + 1)) if total_pages > 0 else [],
        failed_pages=[],
        qa_flagged_count=0,
        verified_count=0,
        synthesized_count=0,
        ui_state={
            "last_processed_page": 0,
            "current_section": "",
            "api_usage": {
                "total_requests": 0,
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_thinking_tokens": 0,
                "estimated_cost_usd": 0.0,
            },
        },
        pill_override=(f"0 / {total_pages}", "idle") if total_pages > 0 else ("Fresh", "idle"),
        md_path=None,
        pdf_path=None,
    )


def find_latest_run_for_pdf(runs_root: Path, pdf_sha256: str) -> Path | None:
    """Return the most recently updated run workspace matching source_pdf_sha256."""
    if not runs_root.is_dir() or not pdf_sha256:
        return None
    matches: list[tuple[tuple[str, str, str], Path]] = []
    for entry in runs_root.iterdir():
        if not entry.is_dir():
            continue
        manifest_file = entry / "manifest.json"
        if not manifest_file.is_file():
            continue
        try:
            data = json.loads(manifest_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        if data.get("source_pdf_sha256") == pdf_sha256:
            sort_key = (
                str(data.get("updated_at", "")),
                str(data.get("created_at", "")),
                entry.name,
            )
            matches.append((sort_key, entry))
    if not matches:
        return None
    matches.sort(key=lambda pair: pair[0], reverse=True)
    return matches[0][1]


def build_v2_snapshot(ws: Workspace) -> V2RunSnapshot:
    """Build a UsageTelemetryCard-compatible snapshot using confirmed Workspace/Model APIs."""
    selected = list(ws.manifest.selected_pages)
    extracted_pages: list[int] = []
    pending_pages: list[int] = []
    failed_pages: list[int] = []
    qa_flagged = 0
    verified = 0
    synthesized = 0

    for p in selected:
        rec = ws.get_page(p)
        status = rec.status if rec is not None else PageStatus.PENDING
        if status in _POST_EXTRACT_STATUSES:
            extracted_pages.append(p)
            if status == PageStatus.QA_FLAGGED:
                qa_flagged += 1
            elif status == PageStatus.VERIFIED:
                verified += 1
            elif status == PageStatus.SYNTHESIZED:
                synthesized += 1
        else:
            pending_pages.append(p)
            if status == PageStatus.FAILED:
                failed_pages.append(p)

    total = len(selected)
    done = len(extracted_pages)
    if total <= 0:
        pill = ("Fresh", "idle")
    elif done == 0 and not failed_pages:
        pill = (f"0 / {total}", "idle")
    elif done == total and qa_flagged == 0:
        pill = ("Complete", "done")
    elif done == total and qa_flagged > 0:
        pill = (f"{done} / {total} ({qa_flagged} flagged)", "warn")
    elif failed_pages:
        pill = (f"{done} / {total} ({len(failed_pages)} failed)", "warn")
    else:
        suffix = f" ({qa_flagged} flagged)" if qa_flagged > 0 else ""
        pill = (f"{done} / {total}{suffix}", "active")

    out_dir = Path(ws.run_dir) / "output"
    md_candidate = (
        Path(ws.manifest.output_md_path)
        if ws.manifest.output_md_path
        else out_dir / "final_study_guide.md"
    )
    md_path = md_candidate if md_candidate.is_file() else None
    pdf_candidate = md_candidate.with_suffix(".pdf")
    pdf_path = pdf_candidate if pdf_candidate.is_file() else None

    ui_state = {
        "last_processed_page": done,
        "current_section": f"QA flagged: {qa_flagged}" if qa_flagged else ws.manifest.active_phase,
        "api_usage": _read_telemetry_summary(ws),
        "v2_extracted_count": done,
        "v2_pending_count": len(pending_pages),
        "v2_failed_count": len(failed_pages),
        "v2_qa_flagged_count": qa_flagged,
        "v2_pill_override": pill,
    }
    return V2RunSnapshot(
        run_dir=Path(ws.run_dir),
        total_pages=total,
        extracted_pages=extracted_pages,
        pending_pages=pending_pages,
        failed_pages=failed_pages,
        qa_flagged_count=qa_flagged,
        verified_count=verified,
        synthesized_count=synthesized,
        ui_state=ui_state,
        pill_override=pill,
        md_path=md_path,
        pdf_path=pdf_path,
        run_status=ws.manifest.status.value,
    )


def _open_workspace(
    run_dir: Path,
    pdf_sha256: str,
    *,
    verify_source_pdf: bool = False,
    expected_pdf_path: Path | None = None,
) -> Workspace:
    ws = Workspace.open(
        run_dir,
        verify_source_pdf=verify_source_pdf,
        expected_pdf_path=expected_pdf_path,
    )
    if pdf_sha256 and ws.manifest.source_pdf_sha256 != pdf_sha256:
        actual = ws.manifest.source_pdf_sha256
        ws.close()
        raise ValueError(
            f"Run '{run_dir.name}' SHA-256 mismatch: expected {pdf_sha256[:12]}..., got {actual[:12]}..."
        )
    return ws


def _create_workspace(runs_root: Path, pdf_path: Path, config: RunConfig) -> Workspace:
    info = probe_pdf_info(pdf_path)
    return Workspace.create(
        runs_root=runs_root,
        source_pdf=pdf_path,
        total_pages=info.total_pages,
        config=config,
    )


def load_v2_snapshot_for_pdf(runs_root: Path, pdf_sha256: str, total_pages: int) -> V2RunSnapshot:
    """Short-lived GUI-thread read; closes SQLite immediately."""
    run_dir = find_latest_run_for_pdf(runs_root, pdf_sha256)
    if run_dir is None:
        return empty_v2_snapshot(total_pages)

    ws: Workspace | None = None
    try:
        ws = _open_workspace(run_dir, pdf_sha256, verify_source_pdf=False)
        return build_v2_snapshot(ws)
    finally:
        if ws is not None:
            ws.close()


def reset_v2_pages_keep_usage(
    run_dir: Path, pdf_sha256: str, *, archive_md: bool = True
) -> V2RunSnapshot:
    """Reset page extraction statuses & records while keeping telemetry & manifest.totals."""
    ws = _open_workspace(run_dir, pdf_sha256, verify_source_pdf=False)
    try:
        if archive_md:
            md_path = (
                Path(ws.manifest.output_md_path)
                if ws.manifest.output_md_path
                else ws.output_dir / "final_study_guide.md"
            )
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            if md_path.is_file():
                shutil.move(str(md_path), str(md_path.with_name(f"{md_path.stem}_{stamp}.md.bak")))
            pdf_path = md_path.with_suffix(".pdf")
            if pdf_path.is_file():
                shutil.move(str(pdf_path), str(pdf_path.with_name(f"{pdf_path.stem}_{stamp}.pdf.bak")))
            ws.manifest.output_md_path = None
        db = _db_path(ws)
        ws.set_status(RunStatus.CREATED, active_phase="reset")
    finally:
        ws.close()

    # Reset SQLite tables with no lingering Workspace connection open.
    now = utc_now_iso()
    conn = sqlite3.connect(str(db), timeout=30.0)
    try:
        conn.execute("PRAGMA foreign_keys=ON;")
        with conn:
            conn.execute(
                """
                UPDATE pages
                SET status = CASE
                    WHEN image_path IS NOT NULL AND image_path != ''
                         AND text_path IS NOT NULL AND text_path != '' THEN 'text_extracted'
                    WHEN image_path IS NOT NULL AND image_path != '' THEN 'rendered'
                    ELSE 'pending'
                END,
                    retry_count = 0,
                    last_error = NULL,
                    updated_at = ?
                """,
                (now,),
            )
            conn.execute("DELETE FROM record_pages")
            conn.execute("DELETE FROM records")
            conn.execute("DELETE FROM qa_issues")
    finally:
        conn.close()

    return load_v2_snapshot_for_pdf(run_dir.parent, pdf_sha256, 0)


def delete_v2_run_workspace(run_dir: Path) -> None:
    """Remove the run folder entirely ('Clear' in v2 mode)."""
    if run_dir.is_dir():
        shutil.rmtree(run_dir)


def _apply_gui_config(ws: Workspace, cfg: RunConfig) -> None:
    cur = ws.manifest.config
    cur.model_name = cfg.model_name
    cur.media_resolution = cfg.media_resolution
    cur.thinking_level = cfg.thinking_level
    cur.input_cost_per_1m_usd = cfg.input_cost_per_1m_usd
    cur.output_cost_per_1m_usd = cfg.output_cost_per_1m_usd
    cur.free_tier_mode = cfg.free_tier_mode
    cur.chunk_size = 1
    _save_manifest(ws)


class EngineWorker(QThread):
    """Runs Engine v2 Stages 1→2→3→4 ('full') or 3→4 offline ('reexport') on a worker thread."""

    progress = Signal(int, int, int, int, int, str)
    telemetry_updated = Signal(dict)
    # (result_path, md_path, total_pages, converted_to_pdf, skipped, notice_msg)
    finished_ok = Signal(str, str, int, bool, bool, str)
    cancelled = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        *,
        mode: str,  # "full" | "reexport"
        secret_buf: Any,
        pdf_path: Path,
        pdf_sha256: str,
        runs_root: Path,
        converter_loader: Callable[[], Callable[..., Path] | None],
        delay_seconds: float,
        test_single_page: bool,
        model_name: str,
        thinking_level: str | None,
        media_resolution: str,
        input_cost_per_1m: float,
        output_cost_per_1m: float,
        render_dpi: int = DEFAULT_RENDER_DPI,
    ) -> None:
        super().__init__()
        self._mode = mode
        self._secret_buf = secret_buf
        self._pdf_path = pdf_path
        self._pdf_sha256 = pdf_sha256 or sha256_file(pdf_path)
        self._runs_root = runs_root
        self._converter_loader = converter_loader
        self._delay_seconds = max(0.0, float(delay_seconds))
        self._test_single_page = bool(test_single_page)
        self._run_config = RunConfig(
            model_name=model_name,
            media_resolution=media_resolution,
            thinking_level=normalize_thinking_level(thinking_level),
            input_cost_per_1m_usd=float(input_cost_per_1m),
            output_cost_per_1m_usd=float(output_cost_per_1m),
            free_tier_mode=(float(input_cost_per_1m) == 0.0 and float(output_cost_per_1m) == 0.0),
            chunk_size=1,
            render_dpi=int(render_dpi),
        )
        self._cancel_event = threading.Event()

    def request_cancel(self) -> None:
        self._cancel_event.set()

    def _cancellable_sleep(self, seconds: float) -> None:
        if seconds <= 0:
            if self._cancel_event.is_set():
                raise InterruptedError("Cancelled")
            return
        if self._cancel_event.wait(seconds):
            raise InterruptedError("Cancelled")

    def _emit_snapshot(
        self, ws: Workspace, chunk_delta: dict[str, Any] | None = None
    ) -> V2RunSnapshot:
        snap = build_v2_snapshot(ws)
        payload: dict[str, Any] = {"state": snap.ui_state}
        if chunk_delta is not None:
            for k in (
                "chunk_input_tokens",
                "chunk_output_tokens",
                "chunk_thinking_tokens",
                "chunk_cost_usd",
                "free_tier_mode",
            ):
                if k in chunk_delta:
                    payload[k] = chunk_delta[k]
        self.telemetry_updated.emit(payload)
        return snap

    def _existing_md_str(self, ws: Workspace | None) -> str:
        if ws is None:
            return ""
        candidate = (
            Path(ws.manifest.output_md_path)
            if ws.manifest.output_md_path
            else Path(ws.run_dir) / "output" / "final_study_guide.md"
        )
        return str(candidate) if candidate.is_file() else ""

    def run(self) -> None:
        ws: Workspace | None = None
        api_key = ""
        skipped_extract = False
        try:
            self._runs_root.mkdir(parents=True, exist_ok=True)
            existing_dir = find_latest_run_for_pdf(self._runs_root, self._pdf_sha256)

            if self._mode == "reexport":
                if existing_dir is None:
                    raise RuntimeError("No existing Engine v2 run found for this PDF.")
                ws = _open_workspace(
                    existing_dir,
                    self._pdf_sha256,
                    verify_source_pdf=True,
                    expected_pdf_path=self._pdf_path,
                )
                if Path(ws.manifest.source_pdf_path).resolve() != self._pdf_path.resolve():
                    ws.manifest.source_pdf_path = str(self._pdf_path.resolve())
                    _save_manifest(ws)
                snap = self._emit_snapshot(ws)
                if snap.extracted_count == 0:
                    raise RuntimeError(
                        "No extracted pages found in state.db yet — run PROCESS BOOK first."
                    )
                skipped_extract = True
            else:
                if existing_dir is not None:
                    ws = _open_workspace(
                        existing_dir,
                        self._pdf_sha256,
                        verify_source_pdf=True,
                        expected_pdf_path=self._pdf_path,
                    )
                    if Path(ws.manifest.source_pdf_path).resolve() != self._pdf_path.resolve():
                        ws.manifest.source_pdf_path = str(self._pdf_path.resolve())
                    _apply_gui_config(ws, self._run_config)
                else:
                    ws = _create_workspace(self._runs_root, self._pdf_path, self._run_config)

                active_ws = ws
                self.progress.emit(
                    2, 0, active_ws.manifest.total_pages, 0, 0, "Stage 1/4: Ingesting PDF..."
                )

                def _on_ingest_progress(done: int, total_sel: int, g_page: int) -> None:
                    pct = 2 + int((done / total_sel) * 7) if total_sel > 0 else 2
                    self.progress.emit(
                        min(9, pct),
                        0,
                        active_ws.manifest.total_pages,
                        done,
                        total_sel,
                        f"Stage 1/4: Ingesting page {g_page} ({done}/{total_sel})...",
                    )

                ingest_res = ingest_pdf(
                    active_ws,
                    is_cancelled=self._cancel_event.is_set,
                    progress_callback=_on_ingest_progress,
                )
                if ingest_res.cancelled or self._cancel_event.is_set():
                    active_ws.set_status(RunStatus.CANCELLED, active_phase="ingest")
                    self.cancelled.emit(self._existing_md_str(active_ws))
                    return

                snap = self._emit_snapshot(active_ws)
                ingest_failed = set(ingest_res.failed_pages)
                pending = [p for p in snap.pending_pages if p not in ingest_failed]
                total_book = snap.total_pages

                if not snap.pending_pages:
                    skipped_extract = True
                elif not pending:
                    skipped_extract = False
                else:
                    targets = pending[:1] if self._test_single_page else pending
                    api_key = self._secret_buf.reveal_once()
                    import hashlib; print("[KEY DEBUG] len=", len(api_key), "sha256[:8]=", hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:8])  # TEMP DEBUG: delete after verifying
                    client = GoogleGenAIClient(api_key=api_key)
                    made_api_call_prev = False
                    consecutive_429 = 0

                    for idx, page_num in enumerate(targets, start=1):
                        if self._cancel_event.is_set():
                            active_ws.set_status(RunStatus.CANCELLED, active_phase="extract")
                            self.cancelled.emit(self._existing_md_str(active_ws))
                            return

                        if made_api_call_prev and self._delay_seconds > 0:
                            wait_pct = 10 + int(((idx - 1) / len(targets)) * 70)
                            self.progress.emit(
                                wait_pct,
                                snap.extracted_count,
                                total_book,
                                idx,
                                len(targets),
                                f"Waiting {int(self._delay_seconds)}s before page {page_num}...",
                            )
                            self._cancellable_sleep(self._delay_seconds)

                        pct = 10 + int(((idx - 1) / len(targets)) * 70)
                        self.progress.emit(
                            pct,
                            snap.extracted_count,
                            total_book,
                            idx,
                            len(targets),
                            f"Stage 2/4: Extracting page {page_num} ({idx}/{len(targets)})...",
                        )

                        def _on_page_telemetry(cb: dict[str, Any]) -> None:
                            self._emit_snapshot(active_ws, chunk_delta=cb)

                        ext_res = extract_pages(
                            active_ws,
                            client,
                            pages=[page_num],
                            force=False,
                            is_cancelled=self._cancel_event.is_set,
                            telemetry_callback=_on_page_telemetry,
                            sleep_fn=self._cancellable_sleep,
                        )
                        snap = self._emit_snapshot(active_ws)
                        made_api_call_prev = ext_res.processed_pages > 0 or bool(
                            ext_res.failed_pages
                        )

                        if ext_res.cancelled or self._cancel_event.is_set():
                            self.cancelled.emit(self._existing_md_str(active_ws))
                            return

                        if getattr(ext_res, "quota_exhausted", False):
                            msg = (
                                getattr(ext_res, "quota_message", "")
                                or "Gemini API quota exhausted — paused cleanly for resume."
                            )
                            active_ws.set_status(RunStatus.PAUSED, active_phase="quota_exhausted")
                            self.failed.emit(redact_secret(msg, api_key))
                            return

                        if ext_res.failed_pages:
                            failed_rec = active_ws.get_page(page_num)
                            err_txt = (failed_rec.last_error or "") if failed_rec else ""
                            err_low = err_txt.lower()

                            if any(
                                tok in err_low
                                for tok in (
                                    "api_key_invalid",
                                    "api key not valid",
                                    "api key expired",
                                    "api key not found",
                                    "unauthenticated",
                                    "permission_denied",
                                    "401 unauthorized",
                                    "403 forbidden",
                                )
                            ):
                                active_ws.set_status(RunStatus.PAUSED, active_phase="auth_error")
                                self.failed.emit(
                                    redact_secret(
                                        f"API key rejected on page {page_num} — stopped immediately. {err_txt}",
                                        api_key,
                                    )
                                )
                                return

                            is_429 = any(
                                tok in err_low
                                for tok in ("429", "resource_exhausted", "too many requests")
                            )
                            is_daily = any(
                                tok in err_low
                                for tok in (
                                    "perday",
                                    "per_day",
                                    "requestsperday",
                                    "daily limit",
                                    "daily quota",
                                )
                            )
                            if is_429 and is_daily:
                                active_ws.set_status(RunStatus.PAUSED, active_phase="quota_exhausted")
                                self.failed.emit(
                                    redact_secret(
                                        f"Daily Gemini API quota (RPD) exhausted on page {page_num} — paused cleanly for resume.",
                                        api_key,
                                    )
                                )
                                return

                            if is_429:
                                consecutive_429 += 1
                                if consecutive_429 >= 3:
                                    active_ws.set_status(RunStatus.PAUSED, active_phase="quota_exhausted")
                                    self.failed.emit(
                                        redact_secret(
                                            f"Stopped after {consecutive_429} consecutive 429 rate-limit/quota failures "
                                            f"(last: page {page_num}) — resume once limits reset.",
                                            api_key,
                                        )
                                    )
                                    return
                            else:
                                consecutive_429 = 0
                        elif ext_res.processed_pages > 0:
                            consecutive_429 = 0

                    api_key = ""
                    client = None

            if self._cancel_event.is_set():
                self.cancelled.emit(self._existing_md_str(ws))
                return

            if snap.extracted_count == 0:
                err_detail = ""
                if snap.failed_pages:
                    first_rec = ws.get_page(snap.failed_pages[0])
                    if first_rec and first_rec.last_error:
                        err_detail = f" (page {snap.failed_pages[0]}: {first_rec.last_error})"
                raise RuntimeError(
                    f"No pages were extracted{err_detail}. Fix the error and retry."
                )

            total_book = ws.manifest.total_pages
            self.progress.emit(84, snap.extracted_count, total_book, 0, 0, "Stage 3/4: Verifying...")
            verify_run(ws, pages=None, clear_existing=True)

            if self._cancel_event.is_set():
                self.cancelled.emit(self._existing_md_str(ws))
                return

            self.progress.emit(90, snap.extracted_count, total_book, 0, 0, "Stage 4/4: Synthesizing...")
            synth_res = synthesize_run(ws)
            md_path = Path(synth_res.md_path)
            ws.manifest.output_md_path = str(md_path)
            _save_manifest(ws)

            snap = self._emit_snapshot(ws)
            if snap.pending_pages or snap.failed_pages:
                ws.set_status(RunStatus.PAUSED, active_phase="synthesized_partial")
            else:
                ws.set_status(RunStatus.COMPLETED, active_phase="done")

            converter = self._converter_loader() if md_path.is_file() else None
            notice_parts: list[str] = []
            if self._mode == "reexport":
                notice_parts.append(
                    f"Re-verified and rebuilt from {snap.extracted_count}/{total_book} extracted pages (0 tokens spent)."
                )
            elif skipped_extract:
                notice_parts.append(
                    f"All {total_book} pages already extracted — re-verified and rebuilt output (0 tokens spent)."
                )
            elif snap.pending_pages:
                notice_parts.append(
                    f"Extracted {snap.extracted_count}/{total_book} pages ({len(snap.pending_pages)} remaining)."
                )
            if snap.failed_pages:
                notice_parts.append(f"Failed pages: {snap.failed_pages}.")
            if snap.qa_flagged_count:
                notice_parts.append(f"QA-flagged pages: {snap.qa_flagged_count}.")
            if not synth_res.audit_ok:
                notice_parts.append(f"Synthesis audit warnings: {len(synth_res.audit_issues)}.")

            if converter is None:
                self.progress.emit(100, snap.extracted_count, total_book, 0, 0, "Markdown saved")
                notice_parts.append("convert_mdpdf.py not found — saved Markdown study guide instead.")
                self.finished_ok.emit(
                    str(md_path),
                    str(md_path),
                    total_book,
                    False,
                    skipped_extract,
                    " ".join(notice_parts),
                )
                return

            pdf_out = md_path.with_suffix(".pdf")
            self.progress.emit(93, snap.extracted_count, total_book, 0, 0, "Exporting PDF...")
            try:
                pdf_res = converter(
                    md_path,
                    pdf_out,
                    progress_callback=lambda m: self.progress.emit(
                        96, snap.extracted_count, total_book, 0, 0, str(m)
                    ),
                )
                final_pdf = Path(pdf_res) if pdf_res else pdf_out
                self.progress.emit(100, snap.extracted_count, total_book, 0, 0, "Study guide complete")
                self.finished_ok.emit(
                    str(final_pdf),
                    str(md_path),
                    total_book,
                    True,
                    skipped_extract,
                    " ".join(notice_parts),
                )
            except Exception as exc:
                self.progress.emit(
                    100, snap.extracted_count, total_book, 0, 0, "Markdown saved (PDF step failed)"
                )
                notice_parts.append(f"PDF export failed: {redact_secret(str(exc), api_key)}")
                self.finished_ok.emit(
                    str(md_path),
                    str(md_path),
                    total_book,
                    False,
                    skipped_extract,
                    " ".join(notice_parts),
                )

        except InterruptedError:
            if ws is not None:
                ws.set_status(RunStatus.CANCELLED, active_phase="extract")
            self.cancelled.emit(self._existing_md_str(ws))
        except Exception as exc:
            if ws is not None:
                ws.set_status(RunStatus.FAILED, active_phase="error")
            self.failed.emit(redact_secret(str(exc), api_key))
        finally:
            api_key = ""
            if ws is not None:
                ws.close()
