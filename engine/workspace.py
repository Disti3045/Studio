from __future__ import annotations

import json
import os
import re
import sqlite3
import tempfile
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import (
    SCHEMA_VERSION,
    ContentRecord,
    ContentType,
    Manifest,
    NumberLocale,
    PageRecord,
    PageStatus,
    QAIssue,
    QASeverity,
    RunConfig,
    RunStatus,
    TelemetryEntry,
    VerificationState,
    sha256_file,
    utc_now_iso,
)

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pages (
    global_page INTEGER PRIMARY KEY,
    status TEXT NOT NULL,
    printed_page_label TEXT,
    image_path TEXT,
    image_sha256 TEXT,
    text_path TEXT,
    text_sha256 TEXT,
    char_count INTEGER NOT NULL DEFAULT 0,
    retry_count INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS records (
    id TEXT PRIMARY KEY,
    page_refs_json TEXT NOT NULL,
    content_type TEXT NOT NULL,
    raw_content TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    verification_state TEXT NOT NULL,
    checksum TEXT NOT NULL,
    number_locale TEXT NOT NULL DEFAULT 'unknown',
    references_json TEXT NOT NULL DEFAULT '[]',
    extraction_pass TEXT NOT NULL DEFAULT 'extract',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS record_pages (
    record_id TEXT NOT NULL,
    global_page INTEGER NOT NULL,
    PRIMARY KEY (record_id, global_page),
    FOREIGN KEY (record_id) REFERENCES records(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_record_pages_page ON record_pages(global_page);
CREATE INDEX IF NOT EXISTS idx_records_type ON records(content_type);
CREATE INDEX IF NOT EXISTS idx_records_state ON records(verification_state);

CREATE TABLE IF NOT EXISTS qa_issues (
    issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_id TEXT NOT NULL,
    severity TEXT NOT NULL,
    message TEXT NOT NULL,
    page_refs_json TEXT NOT NULL,
    record_id TEXT,
    expected TEXT,
    observed TEXT,
    evidence_json TEXT NOT NULL DEFAULT '{}',
    resolved INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_qa_rule ON qa_issues(rule_id);
CREATE INDEX IF NOT EXISTS idx_qa_record ON qa_issues(record_id);
CREATE INDEX IF NOT EXISTS idx_qa_resolved ON qa_issues(resolved);

CREATE TABLE IF NOT EXISTS telemetry (
    entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase TEXT NOT NULL,
    model_name TEXT NOT NULL,
    page_refs_json TEXT NOT NULL,
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    thinking_tokens INTEGER NOT NULL DEFAULT 0,
    cost_usd REAL NOT NULL DEFAULT 0.0,
    free_tier_mode INTEGER NOT NULL DEFAULT 0,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS checkpoints (
    name TEXT PRIMARY KEY,
    payload_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def _slugify(value: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._-")
    return (slug or "run")[:max_len]


def _atomic_write_text(path: Path, text: str) -> None:
    """Write UTF-8 LF text atomically (Windows-safe: close handle before os.replace)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    _atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


class Workspace:
    """Crash-safe workspace combining atomic manifest.json + SQLite WAL state.db."""

    def __init__(self, run_dir: Path, manifest: Manifest) -> None:
        self.run_dir = run_dir.resolve()
        self.manifest = manifest

        self.manifest_path = self.run_dir / "manifest.json"
        self.db_path = self.run_dir / "state.db"
        self.pages_dir = self.run_dir / "pages"
        self.text_dir = self.run_dir / "text"
        self.debug_dir = self.run_dir / "debug"
        self.assets_dir = self.run_dir / "assets"
        self.output_dir = self.run_dir / "output"

        self._ensure_dirs()
        self._conn = self._open_db()
        self._init_schema()

    def _ensure_dirs(self) -> None:
        for d in (self.run_dir, self.pages_dir, self.text_dir, self.debug_dir, self.assets_dir, self.output_dir):
            d.mkdir(parents=True, exist_ok=True)

    def _open_db(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_schema(self) -> None:
        self._conn.executescript(_SCHEMA_SQL)
        with self._tx():
            self._conn.execute(
                "INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)",
                ("schema_version", str(SCHEMA_VERSION)),
            )

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        try:
            yield self._conn
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise

    def __enter__(self) -> Workspace:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def close(self) -> None:
        if getattr(self, "_conn", None) is not None:
            try:
                self._conn.close()
            finally:
                self._conn = None  # type: ignore[assignment]

    # ------------------------------------------------------------------
    # Constructors
    # ------------------------------------------------------------------

    @classmethod
    def create(
        cls,
        runs_root: Path,
        source_pdf: Path,
        total_pages: int,
        *,
        run_id: str | None = None,
        start_page: int = 1,
        end_page: int | None = None,
        config: RunConfig | None = None,
        baseline_md_path: Path | None = None,
        notes: str = "",
    ) -> Workspace:
        pdf_path = source_pdf.resolve()
        if not pdf_path.is_file():
            raise FileNotFoundError(f"Source PDF not found: {pdf_path}")

        pdf_sha = sha256_file(pdf_path)
        if run_id is None:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            run_id = f"{_slugify(pdf_path.stem)}_{pdf_sha[:8]}_{stamp}"
        else:
            run_id = _slugify(run_id, max_len=80)

        run_dir = Path(runs_root).resolve() / run_id
        manifest = Manifest(
            run_id=run_id,
            source_pdf_path=str(pdf_path),
            source_pdf_sha256=pdf_sha,
            total_pages=total_pages,
            start_page=start_page,
            end_page=end_page,
            config=config or RunConfig(),
            baseline_md_path=str(baseline_md_path.resolve()) if baseline_md_path else None,
            notes=notes,
        )

        ws = cls(run_dir, manifest)
        ws.save_manifest()
        ws.seed_pages(manifest.selected_pages)
        return ws

    @classmethod
    def open(
        cls,
        run_dir: Path,
        *,
        verify_source_pdf: bool = True,
        expected_pdf_path: Path | None = None,
    ) -> Workspace:
        manifest_path = Path(run_dir).resolve() / "manifest.json"
        if not manifest_path.is_file():
            raise FileNotFoundError(f"manifest.json not found in {run_dir}")

        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest = Manifest.from_dict(data)

        if verify_source_pdf:
            pdf_to_check = expected_pdf_path.resolve() if expected_pdf_path else Path(manifest.source_pdf_path)
            if not pdf_to_check.is_file():
                raise FileNotFoundError(f"Source PDF missing during resume: {pdf_to_check}")
            actual_sha = sha256_file(pdf_to_check)
            if actual_sha != manifest.source_pdf_sha256:
                raise ValueError(
                    f"Source PDF SHA-256 mismatch for run '{manifest.run_id}': "
                    f"expected {manifest.source_pdf_sha256[:12]}..., got {actual_sha[:12]}..."
                )

        return cls(run_dir, manifest)

    # ------------------------------------------------------------------
    # Manifest & status helpers
    # ------------------------------------------------------------------

    def save_manifest(self) -> None:
        self.manifest.touch()
        _atomic_write_json(self.manifest_path, self.manifest.to_dict())

    def set_status(self, status: RunStatus, *, active_phase: str | None = None) -> None:
        self.manifest.status = status
        if active_phase is not None:
            self.manifest.active_phase = active_phase
        self.save_manifest()

    # ------------------------------------------------------------------
    # Artifact path helpers (relative-path storage for portability)
    # ------------------------------------------------------------------

    def page_image_path(self, global_page: int, ext: str = "png") -> Path:
        return self.pages_dir / f"page_{int(global_page):04d}.{ext.lstrip('.')}"

    def page_text_path(self, global_page: int) -> Path:
        return self.text_dir / f"page_{int(global_page):04d}.txt"

    def write_debug_json(self, name: str, payload: dict[str, Any]) -> Path:
        safe = _slugify(name, max_len=100)
        target = self.debug_dir / f"{safe}.json"
        _atomic_write_json(target, payload)
        return target

    def to_relpath(self, path: Path) -> str:
        return path.resolve().relative_to(self.run_dir).as_posix()

    def resolve_relpath(self, relpath: str) -> Path:
        return (self.run_dir / relpath).resolve()

    # ------------------------------------------------------------------
    # Page CRUD
    # ------------------------------------------------------------------

    def seed_pages(self, page_numbers: Iterable[int]) -> None:
        now = utc_now_iso()
        rows = [(int(p), PageStatus.PENDING.value, now) for p in page_numbers]
        with self._tx():
            self._conn.executemany(
                """
                INSERT OR IGNORE INTO pages(global_page, status, updated_at)
                VALUES (?, ?, ?)
                """,
                rows,
            )

    def upsert_page(self, page: PageRecord) -> None:
        page.updated_at = utc_now_iso()
        with self._tx():
            self._conn.execute(
                """
                INSERT INTO pages(
                    global_page, status, printed_page_label, image_path, image_sha256,
                    text_path, text_sha256, char_count, retry_count, last_error, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(global_page) DO UPDATE SET
                    status=excluded.status,
                    printed_page_label=excluded.printed_page_label,
                    image_path=excluded.image_path,
                    image_sha256=excluded.image_sha256,
                    text_path=excluded.text_path,
                    text_sha256=excluded.text_sha256,
                    char_count=excluded.char_count,
                    retry_count=excluded.retry_count,
                    last_error=excluded.last_error,
                    updated_at=excluded.updated_at
                """,
                (
                    page.global_page,
                    page.status.value,
                    page.printed_page_label,
                    page.image_path,
                    page.image_sha256,
                    page.text_path,
                    page.text_sha256,
                    page.char_count,
                    page.retry_count,
                    page.last_error,
                    page.updated_at,
                ),
            )

    def get_page(self, global_page: int) -> PageRecord | None:
        row = self._conn.execute(
            "SELECT * FROM pages WHERE global_page = ?", (int(global_page),)
        ).fetchone()
        return self._row_to_page(row) if row else None

    def list_pages(self, *, status: PageStatus | None = None) -> list[PageRecord]:
        if status is None:
            rows = self._conn.execute("SELECT * FROM pages ORDER BY global_page ASC").fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM pages WHERE status = ? ORDER BY global_page ASC", (status.value,)
            ).fetchall()
        return [self._row_to_page(r) for r in rows]

    @staticmethod
    def _row_to_page(row: sqlite3.Row) -> PageRecord:
        return PageRecord(
            global_page=row["global_page"],
            status=PageStatus(row["status"]),
            printed_page_label=row["printed_page_label"],
            image_path=row["image_path"],
            image_sha256=row["image_sha256"],
            text_path=row["text_path"],
            text_sha256=row["text_sha256"],
            char_count=row["char_count"],
            retry_count=row["retry_count"],
            last_error=row["last_error"],
            updated_at=row["updated_at"],
        )

    # ------------------------------------------------------------------
    # ContentRecord CRUD
    # ------------------------------------------------------------------

    def upsert_record(self, record: ContentRecord) -> None:
        self.upsert_records([record])

    def upsert_records(self, records: Iterable[ContentRecord]) -> None:
        now = utc_now_iso()
        with self._tx():
            for rec in records:
                rec.updated_at = now
                if not rec.checksum:
                    rec.checksum = rec.compute_expected_checksum()
                self._conn.execute(
                    """
                    INSERT INTO records(
                        id, page_refs_json, content_type, raw_content, payload_json,
                        verification_state, checksum, number_locale, references_json,
                        extraction_pass, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        page_refs_json=excluded.page_refs_json,
                        content_type=excluded.content_type,
                        raw_content=excluded.raw_content,
                        payload_json=excluded.payload_json,
                        verification_state=excluded.verification_state,
                        checksum=excluded.checksum,
                        number_locale=excluded.number_locale,
                        references_json=excluded.references_json,
                        extraction_pass=excluded.extraction_pass,
                        updated_at=excluded.updated_at
                    """,
                    (
                        rec.id,
                        json.dumps(rec.page_refs),
                        rec.content_type.value,
                        rec.raw_content,
                        json.dumps(rec.payload, ensure_ascii=False),
                        rec.verification_state.value,
                        rec.checksum,
                        rec.number_locale.value,
                        json.dumps(rec.references, ensure_ascii=False),
                        rec.extraction_pass,
                        rec.updated_at,
                    ),
                )
                self._conn.execute("DELETE FROM record_pages WHERE record_id = ?", (rec.id,))
                self._conn.executemany(
                    "INSERT INTO record_pages(record_id, global_page) VALUES (?, ?)",
                    [(rec.id, p) for p in rec.page_refs],
                )

    def get_record(self, record_id: str) -> ContentRecord | None:
        row = self._conn.execute("SELECT * FROM records WHERE id = ?", (record_id,)).fetchone()
        return self._row_to_record(row) if row else None

    def query_records(
        self,
        *,
        global_page: int | None = None,
        content_type: ContentType | None = None,
        verification_state: VerificationState | None = None,
        exclude_superseded: bool = False,
    ) -> list[ContentRecord]:
        clauses: list[str] = []
        params: list[Any] = []
        join = ""

        if global_page is not None:
            join = "JOIN record_pages rp ON rp.record_id = r.id"
            clauses.append("rp.global_page = ?")
            params.append(int(global_page))
        if content_type is not None:
            clauses.append("r.content_type = ?")
            params.append(content_type.value)
        if verification_state is not None:
            clauses.append("r.verification_state = ?")
            params.append(verification_state.value)
        if exclude_superseded:
            clauses.append("r.verification_state != ?")
            params.append(VerificationState.SUPERSEDED.value)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT DISTINCT r.* FROM records r {join} {where} ORDER BY r.id ASC"
        rows = self._conn.execute(sql, params).fetchall()
        return [self._row_to_record(r) for r in rows]

    def verify_all_record_checksums(self) -> list[str]:
        """Return list of record IDs whose stored checksum does not match current content."""
        corrupted: list[str] = []
        for rec in self.query_records():
            if not rec.verify_checksum():
                corrupted.append(rec.id)
        return corrupted

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> ContentRecord:
        return ContentRecord(
            id=row["id"],
            page_refs=json.loads(row["page_refs_json"]),
            content_type=ContentType(row["content_type"]),
            raw_content=row["raw_content"],
            payload=json.loads(row["payload_json"]),
            verification_state=VerificationState(row["verification_state"]),
            checksum=row["checksum"],
            number_locale=NumberLocale(row["number_locale"]),
            references=json.loads(row["references_json"]),
            extraction_pass=row["extraction_pass"],
            updated_at=row["updated_at"],
        )

    # ------------------------------------------------------------------
    # QA Issue CRUD
    # ------------------------------------------------------------------

    def add_qa_issues(self, issues: Iterable[QAIssue]) -> list[int]:
        ids: list[int] = []
        with self._tx():
            for issue in issues:
                cur = self._conn.execute(
                    """
                    INSERT INTO qa_issues(
                        rule_id, severity, message, page_refs_json, record_id,
                        expected, observed, evidence_json, resolved, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        issue.rule_id,
                        issue.severity.value,
                        issue.message,
                        json.dumps(issue.page_refs),
                        issue.record_id,
                        issue.expected,
                        issue.observed,
                        json.dumps(issue.evidence, ensure_ascii=False),
                        int(issue.resolved),
                        issue.created_at,
                    ),
                )
                issue.issue_id = int(cur.lastrowid)
                ids.append(issue.issue_id)
        return ids

    def clear_qa_issues(self, *, rule_id: str | None = None) -> int:
        with self._tx():
            if rule_id is None:
                cur = self._conn.execute("DELETE FROM qa_issues")
            else:
                cur = self._conn.execute("DELETE FROM qa_issues WHERE rule_id = ?", (rule_id,))
            return int(cur.rowcount)

    def list_qa_issues(
        self,
        *,
        unresolved_only: bool = False,
        severity: QASeverity | None = None,
        rule_id: str | None = None,
    ) -> list[QAIssue]:
        clauses: list[str] = []
        params: list[Any] = []
        if unresolved_only:
            clauses.append("resolved = 0")
        if severity is not None:
            clauses.append("severity = ?")
            params.append(severity.value)
        if rule_id is not None:
            clauses.append("rule_id = ?")
            params.append(rule_id)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self._conn.execute(
            f"SELECT * FROM qa_issues {where} ORDER BY issue_id ASC", params
        ).fetchall()
        return [
            QAIssue(
                issue_id=r["issue_id"],
                rule_id=r["rule_id"],
                severity=QASeverity(r["severity"]),
                message=r["message"],
                page_refs=json.loads(r["page_refs_json"]),
                record_id=r["record_id"],
                expected=r["expected"],
                observed=r["observed"],
                evidence=json.loads(r["evidence_json"]),
                resolved=bool(r["resolved"]),
                created_at=r["created_at"],
            )
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Telemetry (USD) & Checkpoints
    # ------------------------------------------------------------------

    def record_telemetry(self, entry: TelemetryEntry) -> int:
        with self._tx():
            cur = self._conn.execute(
                """
                INSERT INTO telemetry(
                    phase, model_name, page_refs_json, input_tokens, output_tokens,
                    thinking_tokens, cost_usd, free_tier_mode, latency_ms, notes, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.phase,
                    entry.model_name,
                    json.dumps(entry.page_refs),
                    int(entry.input_tokens),
                    int(entry.output_tokens),
                    int(entry.thinking_tokens),
                    float(entry.cost_usd),
                    int(entry.free_tier_mode),
                    int(entry.latency_ms),
                    entry.notes,
                    entry.created_at,
                ),
            )
            entry.entry_id = int(cur.lastrowid)

        totals = self.get_telemetry_totals()
        self.manifest.totals = totals
        self.save_manifest()
        return entry.entry_id

    def get_telemetry_totals(self) -> dict[str, Any]:
        row = self._conn.execute(
            """
            SELECT
                COALESCE(SUM(input_tokens), 0) AS input_tokens,
                COALESCE(SUM(output_tokens), 0) AS output_tokens,
                COALESCE(SUM(thinking_tokens), 0) AS thinking_tokens,
                COALESCE(SUM(cost_usd), 0.0) AS estimated_cost_usd
            FROM telemetry
            """
        ).fetchone()
        return {
            "input_tokens": int(row["input_tokens"]),
            "output_tokens": int(row["output_tokens"]),
            "thinking_tokens": int(row["thinking_tokens"]),
            "estimated_cost_usd": round(float(row["estimated_cost_usd"]), 6),
        }

    def set_checkpoint(self, name: str, payload: dict[str, Any]) -> None:
        with self._tx():
            self._conn.execute(
                """
                INSERT INTO checkpoints(name, payload_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    payload_json=excluded.payload_json,
                    updated_at=excluded.updated_at
                """,
                (name, json.dumps(payload, ensure_ascii=False), utc_now_iso()),
            )

    def get_checkpoint(self, name: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT payload_json FROM checkpoints WHERE name = ?", (name,)
        ).fetchone()
        return json.loads(row["payload_json"]) if row else None

    def progress_summary(self) -> dict[str, int]:
        rows = self._conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM pages GROUP BY status"
        ).fetchall()
        return {r["status"]: int(r["cnt"]) for r in rows}
