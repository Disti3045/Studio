from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

ENGINE_VERSION = "2.0.0-dev"
SCHEMA_VERSION = 1


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format (seconds precision)."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def canonical_json(obj: Any) -> str:
    """Serialize any JSON-compatible value deterministically for hashing."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def compute_checksum(
    *,
    page_refs: list[int],
    content_type: str,
    raw_content: str,
    payload: dict[str, Any],
    number_locale: str = "unknown",
) -> str:
    """Compute a deterministic SHA-256 checksum for a ContentRecord."""
    blob = canonical_json(
        {
            "page_refs": sorted(set(int(p) for p in page_refs)),
            "content_type": content_type,
            "raw_content": raw_content,
            "payload": payload,
            "number_locale": number_locale,
        }
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Stream-hash a file with SHA-256 without loading it all into memory."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(chunk_size):
            h.update(chunk)
    return h.hexdigest()


class RunStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    PAUSED = "paused"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    FAILED = "failed"


class PageStatus(str, Enum):
    PENDING = "pending"
    RENDERED = "rendered"
    TEXT_EXTRACTED = "text_extracted"
    EXTRACTED = "extracted"
    VERIFIED = "verified"
    QA_FLAGGED = "qa_flagged"
    SYNTHESIZED = "synthesized"
    FAILED = "failed"


class ContentType(str, Enum):
    TEXT = "text"
    TABLE = "table"
    EXERCISE = "exercise"
    FORMULA = "formula"
    DIAGRAM = "diagram"
    GRAPH = "graph"
    IMAGE_REF = "image_ref"
    DEFINITION = "definition"


class VerificationState(str, Enum):
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"
    SUPERSEDED = "superseded"


class NumberLocale(str, Enum):
    UNKNOWN = "unknown"
    EN = "en"
    IT = "it"
    MIXED = "mixed"


class QASeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


def _coerce_enum(enum_cls: type[Enum], value: Any, default: Enum) -> Any:
    if isinstance(value, enum_cls):
        return value
    try:
        return enum_cls(value)
    except (ValueError, TypeError):
        return default


def _normalize_page_refs(page_refs: list[int] | tuple[int, ...] | set[int]) -> list[int]:
    return sorted({int(p) for p in page_refs})


@dataclass
class RunConfig:
    """Snapshot of settings used for a run (costs tracked in USD to match GUI)."""

    model_name: str = ""  # Populated by adapter from process_book.DEFAULT_MODEL
    media_resolution: str = "MEDIA_RESOLUTION_HIGH"
    thinking_level: str = "HIGH"
    input_cost_per_1m_usd: float = 0.0
    output_cost_per_1m_usd: float = 0.0
    free_tier_mode: bool = False
    default_locale: NumberLocale = NumberLocale.UNKNOWN
    chunk_size: int = 1
    render_dpi: int = 200
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "model_name": self.model_name,
            "media_resolution": self.media_resolution,
            "thinking_level": self.thinking_level,
            "input_cost_per_1m_usd": float(self.input_cost_per_1m_usd),
            "output_cost_per_1m_usd": float(self.output_cost_per_1m_usd),
            "free_tier_mode": bool(self.free_tier_mode),
            "default_locale": self.default_locale.value,
            "chunk_size": int(self.chunk_size),
            "render_dpi": int(self.render_dpi),
            "extra": dict(self.extra),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RunConfig:
        return cls(
            model_name=str(data.get("model_name", "")),
            media_resolution=str(data.get("media_resolution", "MEDIA_RESOLUTION_HIGH")),
            thinking_level=str(data.get("thinking_level", "HIGH")),
            input_cost_per_1m_usd=float(data.get("input_cost_per_1m_usd", 0.0)),
            output_cost_per_1m_usd=float(data.get("output_cost_per_1m_usd", 0.0)),
            free_tier_mode=bool(data.get("free_tier_mode", False)),
            default_locale=_coerce_enum(
                NumberLocale, data.get("default_locale", NumberLocale.UNKNOWN.value), NumberLocale.UNKNOWN
            ),
            chunk_size=max(1, int(data.get("chunk_size", 1))),
            render_dpi=max(72, int(data.get("render_dpi", 200))),
            extra=dict(data.get("extra", {})),
        )


@dataclass
class Manifest:
    """Top-level run descriptor persisted atomically to manifest.json."""

    run_id: str
    source_pdf_path: str
    source_pdf_sha256: str
    total_pages: int
    start_page: int = 1
    end_page: int | None = None
    engine_version: str = ENGINE_VERSION
    schema_version: int = SCHEMA_VERSION
    status: RunStatus = RunStatus.CREATED
    active_phase: str = "init"
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
    config: RunConfig = field(default_factory=RunConfig)
    totals: dict[str, Any] = field(
        default_factory=lambda: {
            "input_tokens": 0,
            "output_tokens": 0,
            "thinking_tokens": 0,
            "estimated_cost_usd": 0.0,
        }
    )
    output_md_path: str | None = None
    baseline_md_path: str | None = None
    notes: str = ""

    def __post_init__(self) -> None:
        if self.total_pages < 0:
            raise ValueError(f"total_pages must be >= 0, got {self.total_pages}")
        if self.end_page is None:
            self.end_page = self.total_pages
        if self.total_pages > 0 and not (1 <= self.start_page <= self.end_page <= self.total_pages):
            raise ValueError(
                f"Invalid page range [{self.start_page}, {self.end_page}] for total_pages={self.total_pages}"
            )

    @property
    def selected_pages(self) -> range:
        if self.total_pages == 0 or self.end_page is None:
            return range(0)
        return range(self.start_page, self.end_page + 1)

    def touch(self) -> None:
        self.updated_at = utc_now_iso()

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "source_pdf_path": self.source_pdf_path,
            "source_pdf_sha256": self.source_pdf_sha256,
            "total_pages": int(self.total_pages),
            "start_page": int(self.start_page),
            "end_page": int(self.end_page) if self.end_page is not None else None,
            "engine_version": self.engine_version,
            "schema_version": int(self.schema_version),
            "status": self.status.value,
            "active_phase": self.active_phase,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "config": self.config.to_dict(),
            "totals": dict(self.totals),
            "output_md_path": self.output_md_path,
            "baseline_md_path": self.baseline_md_path,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Manifest:
        return cls(
            run_id=str(data["run_id"]),
            source_pdf_path=str(data["source_pdf_path"]),
            source_pdf_sha256=str(data["source_pdf_sha256"]),
            total_pages=int(data["total_pages"]),
            start_page=int(data.get("start_page", 1)),
            end_page=int(data["end_page"]) if data.get("end_page") is not None else None,
            engine_version=str(data.get("engine_version", ENGINE_VERSION)),
            schema_version=int(data.get("schema_version", SCHEMA_VERSION)),
            status=_coerce_enum(RunStatus, data.get("status", RunStatus.CREATED.value), RunStatus.CREATED),
            active_phase=str(data.get("active_phase", "init")),
            created_at=str(data.get("created_at", utc_now_iso())),
            updated_at=str(data.get("updated_at", utc_now_iso())),
            config=RunConfig.from_dict(data.get("config", {})),
            totals=dict(
                data.get(
                    "totals",
                    {
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "thinking_tokens": 0,
                        "estimated_cost_usd": 0.0,
                    },
                )
            ),
            output_md_path=data.get("output_md_path"),
            baseline_md_path=data.get("baseline_md_path"),
            notes=str(data.get("notes", "")),
        )


@dataclass
class PageRecord:
    """Tracks per-page artifacts and lifecycle status using 1-based global PDF page numbers."""

    global_page: int
    status: PageStatus = PageStatus.PENDING
    printed_page_label: str | None = None
    image_path: str | None = None
    image_sha256: str | None = None
    text_path: str | None = None
    text_sha256: str | None = None
    char_count: int = 0
    retry_count: int = 0
    last_error: str | None = None
    updated_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        if self.global_page < 1:
            raise ValueError(f"global_page must be >= 1, got {self.global_page}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "global_page": int(self.global_page),
            "status": self.status.value,
            "printed_page_label": self.printed_page_label,
            "image_path": self.image_path,
            "image_sha256": self.image_sha256,
            "text_path": self.text_path,
            "text_sha256": self.text_sha256,
            "char_count": int(self.char_count),
            "retry_count": int(self.retry_count),
            "last_error": self.last_error,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PageRecord:
        return cls(
            global_page=int(data["global_page"]),
            status=_coerce_enum(PageStatus, data.get("status", PageStatus.PENDING.value), PageStatus.PENDING),
            printed_page_label=data.get("printed_page_label"),
            image_path=data.get("image_path"),
            image_sha256=data.get("image_sha256"),
            text_path=data.get("text_path"),
            text_sha256=data.get("text_sha256"),
            char_count=int(data.get("char_count", 0)),
            retry_count=int(data.get("retry_count", 0)),
            last_error=data.get("last_error"),
            updated_at=str(data.get("updated_at", utc_now_iso())),
        )


@dataclass
class ContentRecord:
    """Structured extracted item aligned with tests/fixtures/expected_discrepancies.json."""

    id: str
    page_refs: list[int]
    content_type: ContentType
    raw_content: str
    payload: dict[str, Any] = field(default_factory=dict)
    verification_state: VerificationState = VerificationState.UNVERIFIED
    checksum: str = ""
    number_locale: NumberLocale = NumberLocale.UNKNOWN
    references: list[str] = field(default_factory=list)
    extraction_pass: str = "extract"
    updated_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        self.page_refs = _normalize_page_refs(self.page_refs)
        if not self.page_refs:
            raise ValueError(f"ContentRecord '{self.id}' requires at least one page_ref")
        if any(p < 1 for p in self.page_refs):
            raise ValueError(f"ContentRecord '{self.id}' has invalid page_ref < 1: {self.page_refs}")
        self.content_type = _coerce_enum(ContentType, self.content_type, ContentType.TEXT)
        self.verification_state = _coerce_enum(
            VerificationState, self.verification_state, VerificationState.UNVERIFIED
        )
        self.number_locale = _coerce_enum(NumberLocale, self.number_locale, NumberLocale.UNKNOWN)
        self.references = sorted(set(str(r) for r in self.references))
        if not self.checksum:
            self.checksum = self.compute_expected_checksum()

    def compute_expected_checksum(self) -> str:
        return compute_checksum(
            page_refs=self.page_refs,
            content_type=self.content_type.value,
            raw_content=self.raw_content,
            payload=self.payload,
            number_locale=self.number_locale.value,
        )

    def verify_checksum(self) -> bool:
        return self.checksum == self.compute_expected_checksum()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "page_refs": list(self.page_refs),
            "content_type": self.content_type.value,
            "raw_content": self.raw_content,
            "payload": dict(self.payload),
            "verification_state": self.verification_state.value,
            "checksum": self.checksum,
            "number_locale": self.number_locale.value,
            "references": list(self.references),
            "extraction_pass": self.extraction_pass,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ContentRecord:
        return cls(
            id=str(data["id"]),
            page_refs=list(data["page_refs"]),
            content_type=_coerce_enum(ContentType, data.get("content_type", ContentType.TEXT.value), ContentType.TEXT),
            raw_content=str(data.get("raw_content", "")),
            payload=dict(data.get("payload", {})),
            verification_state=_coerce_enum(
                VerificationState,
                data.get("verification_state", VerificationState.UNVERIFIED.value),
                VerificationState.UNVERIFIED,
            ),
            checksum=str(data.get("checksum", "")),
            number_locale=_coerce_enum(
                NumberLocale, data.get("number_locale", NumberLocale.UNKNOWN.value), NumberLocale.UNKNOWN
            ),
            references=list(data.get("references", [])),
            extraction_pass=str(data.get("extraction_pass", "extract")),
            updated_at=str(data.get("updated_at", utc_now_iso())),
        )


@dataclass
class QAIssue:
    """Deterministic or model-assisted QA finding attached to pages/records."""

    rule_id: str
    severity: QASeverity
    message: str
    page_refs: list[int]
    record_id: str | None = None
    expected: str | None = None
    observed: str | None = None
    evidence: dict[str, Any] = field(default_factory=dict)
    resolved: bool = False
    issue_id: int | None = None
    created_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        self.page_refs = _normalize_page_refs(self.page_refs)
        self.severity = _coerce_enum(QASeverity, self.severity, QASeverity.WARNING)

    def to_dict(self) -> dict[str, Any]:
        return {
            "issue_id": self.issue_id,
            "rule_id": self.rule_id,
            "severity": self.severity.value,
            "message": self.message,
            "page_refs": list(self.page_refs),
            "record_id": self.record_id,
            "expected": self.expected,
            "observed": self.observed,
            "evidence": dict(self.evidence),
            "resolved": bool(self.resolved),
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> QAIssue:
        return cls(
            issue_id=int(data["issue_id"]) if data.get("issue_id") is not None else None,
            rule_id=str(data["rule_id"]),
            severity=_coerce_enum(QASeverity, data.get("severity", QASeverity.WARNING.value), QASeverity.WARNING),
            message=str(data["message"]),
            page_refs=list(data.get("page_refs", [])),
            record_id=data.get("record_id"),
            expected=data.get("expected"),
            observed=data.get("observed"),
            evidence=dict(data.get("evidence", {})),
            resolved=bool(data.get("resolved", False)),
            created_at=str(data.get("created_at", utc_now_iso())),
        )


@dataclass
class TelemetryEntry:
    """Append-only LLM usage/cost entry (USD, aligned with process_book.py)."""

    phase: str
    model_name: str
    page_refs: list[int] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    cost_usd: float = 0.0
    free_tier_mode: bool = False
    latency_ms: int = 0
    notes: str = ""
    entry_id: int | None = None
    created_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        self.page_refs = _normalize_page_refs(self.page_refs)

    def to_callback_dict(self, state: dict[str, Any] | None = None) -> dict[str, Any]:
        """Match the telemetry_callback dict shape expected by study_guide_app.py."""
        return {
            "chunk_input_tokens": int(self.input_tokens),
            "chunk_output_tokens": int(self.output_tokens),
            "chunk_thinking_tokens": int(self.thinking_tokens),
            "chunk_cost_usd": float(self.cost_usd),
            "free_tier_mode": bool(self.free_tier_mode),
            "state": state if state is not None else {},
        }
