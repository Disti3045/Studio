from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import (
    ContentRecord,
    ContentType,
    NumberLocale,
    PageStatus,
    QAIssue,
    QASeverity,
    VerificationState,
)
from .pdf_ingest import render_single_page
from .schemas import detect_number_locale
from .workspace import Workspace

VERIFY_RULE_IDS: tuple[str, ...] = (
    "VERIFY_CHECKSUM_MISMATCH",
    "VERIFY_PAGE_REF_MISSING",
    "VERIFY_EMPTY_CONTENT",
    "VERIFY_TEXT_GROUNDING",
    "VERIFY_NUMBER_GROUNDING",
    "VERIFY_NUMBER_LOCALE_MISMATCH",
    "VERIFY_DIAGRAM_STRUCTURE",
    "VERIFY_MERMAID_SYNTAX",
    "VERIFY_MERMAID_SANITIZER_GAP",
    "VERIFY_IMAGE_COVER_SKIPPED",
    "VERIFY_IMAGE_BBOX_INVALID",
    "VERIFY_IMAGE_CROP_FAILED",
)

_VALID_EDGE_DIRECTIONS = {"forward", "bidirectional", "undirected"}
_VALID_EDGE_STYLES = {"solid", "dashed", "dotted"}
_VERIFIABLE_PAGE_STATUSES = {
    PageStatus.EXTRACTED,
    PageStatus.VERIFIED,
    PageStatus.QA_FLAGGED,
}

_APOSTROPHE_TRANS = str.maketrans({
    "\u2018": "'",
    "\u2019": "'",
    "\u201b": "'",
    "\u02bc": "'",
    "\u2032": "'",
})
_LATIN = "A-Za-z\u00c0-\u024f"
_BULLET_CHARS = "-\u2022\u2013\u2014*"
_DEHYPHEN_RE = re.compile(rf"([{_LATIN}])-\s*\n\s*([{_LATIN}])")
_LIST_PREFIX_RE = re.compile(rf"^\s*(?:\d+[.)]|[A-Za-z][.)]|[{_BULLET_CHARS}])\s+", re.MULTILINE)
_SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([?!.,;:])")
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
_NUMBER_RE = re.compile(rf"(?<![0-9{_LATIN}])[-+]?\d+(?:[.,]\d+)*(?![0-9{_LATIN}])")

_MERMAID_HEADER_RE = re.compile(
    r"^(?:flowchart|graph|sequenceDiagram|classDiagram|stateDiagram(?:-v2)?|"
    r"erDiagram|gantt|pie|mindmap|timeline|gitGraph|journey|quadrantChart|"
    r"requirementDiagram|C4\w+|xychart-beta|block-beta)\b",
    re.IGNORECASE,
)
_MERMAID_SPACE_BRACKET_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\s+\[")
_MERMAID_UNQUOTED_BRACKET_RE = re.compile(r'\b[A-Za-z_][A-Za-z0-9_]*\[(?!")[^\]]+\]')
_MERMAID_HTML_TAG_RE = re.compile(r"</?(?:b|i|em|strong|span)\b[^>]*>", re.IGNORECASE)
_MERMAID_EXT_ARROW_RE = re.compile(r"<-\.->|-\.->|-\.-|<-->")

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


@dataclass
class VerifyResult:
    records_checked: int = 0
    verified_records: int = 0
    needs_review_records: int = 0
    failed_records: int = 0
    pages_verified: int = 0
    pages_qa_flagged: int = 0
    assets_cropped: int = 0
    assets_reused: int = 0
    assets_skipped_cover: int = 0
    issues_total: int = 0
    issues_by_severity: dict[str, int] = field(default_factory=dict)
    report_path: str = ""


def _normalize_for_match(text: str) -> str:
    s = unicodedata.normalize("NFKC", text or "").translate(_APOSTROPHE_TRANS)
    s = _DEHYPHEN_RE.sub(r"\1\2", s)
    s = _LIST_PREFIX_RE.sub("", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    s = _SPACE_BEFORE_PUNCT_RE.sub(r"\1", s)
    return s


def _extract_tokens(text: str) -> list[str]:
    norm = _normalize_for_match(text)
    return _TOKEN_RE.findall(norm)


def _extract_numbers(text: str) -> list[str]:
    s = unicodedata.normalize("NFKC", text or "").translate(_APOSTROPHE_TRANS)
    s = _LIST_PREFIX_RE.sub("", s)
    return _NUMBER_RE.findall(s)


def _load_page_debug(ws: Workspace, global_page: int) -> dict[str, Any]:
    dbg_path = ws.debug_dir / f"extract_p{int(global_page):04d}.json"
    if not dbg_path.is_file():
        return {}
    try:
        data = json.loads(dbg_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _inspect_png(path: Path) -> tuple[bool, dict[str, Any]]:
    if not path.is_file():
        return False, {"error": "file_missing"}
    try:
        size = path.stat().st_size
        if size <= 0:
            return False, {"error": "empty_file"}
        with path.open("rb") as f:
            header = f.read(8)
        if header != _PNG_MAGIC:
            return False, {"error": "bad_png_magic"}
    except OSError as exc:
        return False, {"error": str(exc)}

    try:
        from PIL import Image  # type: ignore[import-not-found]

        with Image.open(path) as im:
            im.load()
            w, h = im.size
        if w <= 1 or h <= 1:
            return False, {"error": f"degenerate_dimensions_{w}x{h}"}
        return True, {"width": w, "height": h, "bytes": size}
    except ImportError:
        return True, {"bytes": size}
    except Exception as exc:
        return False, {"error": f"pil_open_failed: {exc}"}


def _validate_bbox(bbox: Any) -> tuple[float, float, float, float] | None:
    if not isinstance(bbox, list) or len(bbox) != 4:
        return None
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in bbox):
        return None
    x0, y0, x1, y1 = (float(v) for v in bbox)
    if not (0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0):
        return None
    return (x0, y0, x1, y1)


def _check_empty_content(rec: ContentRecord, issues: list[QAIssue]) -> None:
    ct = rec.content_type
    payload = rec.payload or {}
    if ct != ContentType.IMAGE_REF and not rec.raw_content.strip():
        issues.append(
            QAIssue(
                rule_id="VERIFY_EMPTY_CONTENT",
                severity=QASeverity.WARNING,
                message=f"Record '{rec.id}' has empty raw_content.",
                page_refs=rec.page_refs,
                record_id=rec.id,
            )
        )
        return

    if ct == ContentType.DEFINITION:
        if not str(payload.get("term") or "").strip() or not str(payload.get("definition") or "").strip():
            issues.append(
                QAIssue(
                    rule_id="VERIFY_EMPTY_CONTENT",
                    severity=QASeverity.WARNING,
                    message=f"Definition '{rec.id}' is missing 'term' or 'definition' in payload.",
                    page_refs=rec.page_refs,
                    record_id=rec.id,
                )
            )
    elif ct == ContentType.TABLE:
        rows = payload.get("rows")
        if not isinstance(rows, list) or not rows:
            issues.append(
                QAIssue(
                    rule_id="VERIFY_EMPTY_CONTENT",
                    severity=QASeverity.WARNING,
                    message=f"Table '{rec.id}' has no rows in payload.",
                    page_refs=rec.page_refs,
                    record_id=rec.id,
                )
            )
    elif ct == ContentType.FORMULA:
        if not str(payload.get("expression") or "").strip():
            issues.append(
                QAIssue(
                    rule_id="VERIFY_EMPTY_CONTENT",
                    severity=QASeverity.WARNING,
                    message=f"Formula '{rec.id}' has empty 'expression' in payload.",
                    page_refs=rec.page_refs,
                    record_id=rec.id,
                )
            )


def _check_text_grounding(
    rec: ContentRecord,
    native_text: str,
    issues: list[QAIssue],
) -> dict[str, Any]:
    if not native_text.strip():
        return {"status": "skipped_no_native_text"}
    if not rec.raw_content.strip():
        return {"status": "skipped_empty_raw"}

    ext_norm = _normalize_for_match(rec.raw_content)
    nat_norm = _normalize_for_match(native_text)
    if ext_norm and ext_norm in nat_norm:
        return {"status": "exact_match", "coverage": 1.0}

    ext_tokens = _extract_tokens(rec.raw_content)
    if not ext_tokens:
        return {"status": "skipped_no_tokens"}
    nat_counts = Counter(_extract_tokens(native_text))
    ext_counts = Counter(ext_tokens)
    matched = sum(min(cnt, nat_counts.get(tok, 0)) for tok, cnt in ext_counts.items())
    coverage = matched / sum(ext_counts.values())

    missing_tokens: list[str] = []
    for tok, cnt in ext_counts.items():
        deficit = cnt - nat_counts.get(tok, 0)
        if deficit > 0:
            missing_tokens.extend([tok] * deficit)

    if coverage >= 0.95:
        if missing_tokens:
            issues.append(
                QAIssue(
                    rule_id="VERIFY_TEXT_GROUNDING",
                    severity=QASeverity.INFO,
                    message=f"Minor native-text diff on '{rec.id}' (token coverage {coverage:.1%}).",
                    page_refs=rec.page_refs,
                    record_id=rec.id,
                    evidence={"coverage": round(coverage, 4), "missing_tokens": missing_tokens[:20]},
                )
            )
        return {"status": "high_token_match", "coverage": round(coverage, 4), "missing_tokens": missing_tokens[:20]}

    severity = QASeverity.INFO if rec.content_type == ContentType.DIAGRAM else QASeverity.WARNING
    issues.append(
        QAIssue(
            rule_id="VERIFY_TEXT_GROUNDING",
            severity=severity,
            message=(
                f"Text grounding coverage {coverage:.1%} for '{rec.id}' against native PDF text."
                + (" (May include text embedded in raster shapes/images.)" if coverage < 0.95 else "")
            ),
            page_refs=rec.page_refs,
            record_id=rec.id,
            evidence={"coverage": round(coverage, 4), "missing_tokens": missing_tokens[:30]},
        )
    )
    return {"status": "partial_match", "coverage": round(coverage, 4), "missing_tokens": missing_tokens[:30]}


def _check_numbers(
    rec: ContentRecord,
    native_text: str,
    issues: list[QAIssue],
) -> None:
    if rec.content_type == ContentType.IMAGE_REF or not rec.raw_content.strip():
        return

    detected = detect_number_locale(rec.raw_content)
    if (
        rec.number_locale in {NumberLocale.EN, NumberLocale.IT}
        and detected in {NumberLocale.EN, NumberLocale.IT}
        and rec.number_locale != detected
    ):
        issues.append(
            QAIssue(
                rule_id="VERIFY_NUMBER_LOCALE_MISMATCH",
                severity=QASeverity.WARNING,
                message=(
                    f"Declared number_locale '{rec.number_locale.value}' conflicts with "
                    f"detected '{detected.value}' on '{rec.id}'."
                ),
                page_refs=rec.page_refs,
                record_id=rec.id,
                expected=detected.value,
                observed=rec.number_locale.value,
            )
        )

    if not native_text.strip():
        return

    ext_nums = _extract_numbers(rec.raw_content)
    if not ext_nums:
        return
    nat_nums = set(_extract_numbers(native_text))
    nat_digits = {re.sub(r"[.,]", "", n) for n in nat_nums}

    missing_literal: list[str] = []
    locale_drift: list[str] = []
    for num in ext_nums:
        if num in nat_nums:
            continue
        if re.sub(r"[.,]", "", num) in nat_digits:
            locale_drift.append(num)
        else:
            missing_literal.append(num)

    if locale_drift:
        issues.append(
            QAIssue(
                rule_id="VERIFY_NUMBER_GROUNDING",
                severity=QASeverity.WARNING,
                message=f"Possible decimal/thousands separator drift on '{rec.id}'.",
                page_refs=rec.page_refs,
                record_id=rec.id,
                observed=", ".join(sorted(set(locale_drift))[:15]),
            )
        )
    if missing_literal:
        issues.append(
            QAIssue(
                rule_id="VERIFY_NUMBER_GROUNDING",
                severity=QASeverity.WARNING,
                message=f"Numeric tokens on '{rec.id}' not found verbatim in native PDF text.",
                page_refs=rec.page_refs,
                record_id=rec.id,
                observed=", ".join(sorted(set(missing_literal))[:15]),
            )
        )


def _check_diagram(rec: ContentRecord, issues: list[QAIssue]) -> None:
    payload = rec.payload or {}
    nodes = payload.get("nodes")
    edges = payload.get("edges")

    node_ids: set[str] = set()
    if not isinstance(nodes, list) or not nodes:
        issues.append(
            QAIssue(
                rule_id="VERIFY_DIAGRAM_STRUCTURE",
                severity=QASeverity.WARNING,
                message=f"Diagram '{rec.id}' has missing or empty 'nodes'.",
                page_refs=rec.page_refs,
                record_id=rec.id,
            )
        )
    else:
        for i, node in enumerate(nodes):
            if not isinstance(node, dict):
                issues.append(
                    QAIssue(
                        rule_id="VERIFY_DIAGRAM_STRUCTURE",
                        severity=QASeverity.ERROR,
                        message=f"Diagram '{rec.id}' nodes[{i}] is not an object.",
                        page_refs=rec.page_refs,
                        record_id=rec.id,
                    )
                )
                continue
            nid = str(node.get("id") or "").strip()
            if not nid:
                issues.append(
                    QAIssue(
                        rule_id="VERIFY_DIAGRAM_STRUCTURE",
                        severity=QASeverity.ERROR,
                        message=f"Diagram '{rec.id}' nodes[{i}] has empty 'id'.",
                        page_refs=rec.page_refs,
                        record_id=rec.id,
                    )
                )
            elif nid in node_ids:
                issues.append(
                    QAIssue(
                        rule_id="VERIFY_DIAGRAM_STRUCTURE",
                        severity=QASeverity.WARNING,
                        message=f"Diagram '{rec.id}' has duplicate node id '{nid}'.",
                        page_refs=rec.page_refs,
                        record_id=rec.id,
                    )
                )
            else:
                node_ids.add(nid)

    if isinstance(edges, list):
        for i, edge in enumerate(edges):
            if not isinstance(edge, dict):
                issues.append(
                    QAIssue(
                        rule_id="VERIFY_DIAGRAM_STRUCTURE",
                        severity=QASeverity.ERROR,
                        message=f"Diagram '{rec.id}' edges[{i}] is not an object.",
                        page_refs=rec.page_refs,
                        record_id=rec.id,
                    )
                )
                continue
            src = str(edge.get("from") or "").strip()
            dst = str(edge.get("to") or "").strip()
            if node_ids and (src not in node_ids or dst not in node_ids):
                issues.append(
                    QAIssue(
                        rule_id="VERIFY_DIAGRAM_STRUCTURE",
                        severity=QASeverity.ERROR,
                        message=f"Diagram '{rec.id}' edges[{i}] references unknown node(s): {src!r} -> {dst!r}.",
                        page_refs=rec.page_refs,
                        record_id=rec.id,
                        evidence={"known_node_ids": sorted(node_ids)},
                    )
                )
            direction = str(edge.get("direction") or "").strip().lower()
            if direction not in _VALID_EDGE_DIRECTIONS:
                issues.append(
                    QAIssue(
                        rule_id="VERIFY_DIAGRAM_STRUCTURE",
                        severity=QASeverity.WARNING,
                        message=f"Diagram '{rec.id}' edges[{i}] has invalid direction {direction!r}.",
                        page_refs=rec.page_refs,
                        record_id=rec.id,
                    )
                )
            style = str(edge.get("style") or "").strip().lower()
            if style not in _VALID_EDGE_STYLES:
                issues.append(
                    QAIssue(
                        rule_id="VERIFY_DIAGRAM_STRUCTURE",
                        severity=QASeverity.WARNING,
                        message=f"Diagram '{rec.id}' edges[{i}] has invalid style {style!r}.",
                        page_refs=rec.page_refs,
                        record_id=rec.id,
                    )
                )
    elif edges is not None:
        issues.append(
            QAIssue(
                rule_id="VERIFY_DIAGRAM_STRUCTURE",
                severity=QASeverity.ERROR,
                message=f"Diagram '{rec.id}' 'edges' is not a list.",
                page_refs=rec.page_refs,
                record_id=rec.id,
            )
        )

    hint = payload.get("mermaid_hint")
    if isinstance(hint, str) and hint.strip():
        lines = [ln.strip() for ln in hint.splitlines() if ln.strip() and not ln.strip().startswith("%%")]
        if lines and not _MERMAID_HEADER_RE.match(lines[0]):
            issues.append(
                QAIssue(
                    rule_id="VERIFY_MERMAID_SYNTAX",
                    severity=QASeverity.WARNING,
                    message=f"Diagram '{rec.id}' mermaid_hint is missing a Mermaid header line.",
                    page_refs=rec.page_refs,
                    record_id=rec.id,
                    expected="flowchart TD\\n...",
                    observed=lines[0][:120],
                )
            )
        if "$" in hint:
            issues.append(
                QAIssue(
                    rule_id="VERIFY_MERMAID_SYNTAX",
                    severity=QASeverity.WARNING,
                    message=f"Diagram '{rec.id}' mermaid_hint contains '$' (forbidden in Mermaid labels).",
                    page_refs=rec.page_refs,
                    record_id=rec.id,
                )
            )
        if _MERMAID_HTML_TAG_RE.search(hint):
            issues.append(
                QAIssue(
                    rule_id="VERIFY_MERMAID_SYNTAX",
                    severity=QASeverity.WARNING,
                    message=f"Diagram '{rec.id}' mermaid_hint contains disallowed HTML formatting tags.",
                    page_refs=rec.page_refs,
                    record_id=rec.id,
                )
            )
        for ln in lines:
            if ln.lower().startswith("subgraph "):
                continue
            if _MERMAID_SPACE_BRACKET_RE.search(ln):
                issues.append(
                    QAIssue(
                        rule_id="VERIFY_MERMAID_SYNTAX",
                        severity=QASeverity.WARNING,
                        message=f"Diagram '{rec.id}' mermaid_hint has space before '['.",
                        page_refs=rec.page_refs,
                        record_id=rec.id,
                        observed=ln[:120],
                    )
                )
                break
        for ln in lines:
            if ln.lower().startswith("subgraph "):
                continue
            if _MERMAID_UNQUOTED_BRACKET_RE.search(ln):
                issues.append(
                    QAIssue(
                        rule_id="VERIFY_MERMAID_SYNTAX",
                        severity=QASeverity.WARNING,
                        message=f"Diagram '{rec.id}' mermaid_hint contains unquoted [...] node label.",
                        page_refs=rec.page_refs,
                        record_id=rec.id,
                        observed=ln[:120],
                    )
                )
                break
        ext_arrows = sorted(set(_MERMAID_EXT_ARROW_RE.findall(hint)))
        if ext_arrows:
            issues.append(
                QAIssue(
                    rule_id="VERIFY_MERMAID_SANITIZER_GAP",
                    severity=QASeverity.INFO,
                    message=(
                        f"Diagram '{rec.id}' mermaid_hint uses arrow token(s) {ext_arrows}; "
                        "verify convert_mdpdf.py sanitizer lookahead & Mermaid render before Stage 4."
                    ),
                    page_refs=rec.page_refs,
                    record_id=rec.id,
                    evidence={"arrow_tokens": ext_arrows},
                )
            )


def _check_and_crop_image(
    ws: Workspace,
    rec: ContentRecord,
    page_debug: dict[str, Any],
    *,
    crop_images: bool,
    force_recrop: bool,
    asset_dpi: int,
    checksum_ok: bool,
    issues: list[QAIssue],
    result: VerifyResult,
) -> dict[str, Any]:
    if page_debug.get("is_blank_or_cover"):
        result.assets_skipped_cover += 1
        issues.append(
            QAIssue(
                rule_id="VERIFY_IMAGE_COVER_SKIPPED",
                severity=QASeverity.INFO,
                message=f"Skipped cropping '{rec.id}' because page {rec.page_refs[0]} is marked blank/cover.",
                page_refs=rec.page_refs,
                record_id=rec.id,
            )
        )
        return {"status": "skipped_cover"}

    bbox = _validate_bbox(rec.payload.get("bbox"))
    if bbox is None:
        issues.append(
            QAIssue(
                rule_id="VERIFY_IMAGE_BBOX_INVALID",
                severity=QASeverity.WARNING,
                message=f"image_ref '{rec.id}' has missing or invalid bbox: {rec.payload.get('bbox')!r}.",
                page_refs=rec.page_refs,
                record_id=rec.id,
                observed=repr(rec.payload.get("bbox")),
            )
        )
        return {"status": "invalid_bbox"}

    if not crop_images:
        return {"status": "crop_disabled", "bbox": list(bbox)}

    target = ws.assets_dir / f"{rec.id}.png"
    rel_asset = f"assets/{rec.id}.png"
    reused = False

    if (not force_recrop) and target.is_file():
        ok, meta = _inspect_png(target)
        if ok:
            reused = True
            result.assets_reused += 1
        else:
            ok = False
    else:
        ok = False
        meta = {}

    if not ok:
        try:
            pdf_path = Path(ws.manifest.source_pdf_path)
            if not pdf_path.is_file():
                raise FileNotFoundError(f"Source PDF missing: {pdf_path}")
            render_single_page(
                pdf_path,
                rec.page_refs[0],
                target,
                dpi=asset_dpi,
                bbox=bbox,
            )
            ok, meta = _inspect_png(target)
            if not ok:
                raise RuntimeError(f"Cropped PNG failed inspection: {meta}")
            result.assets_cropped += 1
        except Exception as exc:
            issues.append(
                QAIssue(
                    rule_id="VERIFY_IMAGE_CROP_FAILED",
                    severity=QASeverity.ERROR,
                    message=f"Failed to crop '{rec.id}' from page {rec.page_refs[0]}: {exc}",
                    page_refs=rec.page_refs,
                    record_id=rec.id,
                    evidence={"bbox": list(bbox), "target": rel_asset},
                )
            )
            return {"status": "crop_failed", "error": str(exc)}

    if rec.payload.get("asset_path") != rel_asset:
        rec.payload["asset_path"] = rel_asset
        if checksum_ok:
            rec.checksum = rec.compute_expected_checksum()

    return {"status": "reused" if reused else "cropped", "asset_path": rel_asset, "png": meta}


def verify_run(
    ws: Workspace,
    *,
    pages: list[int] | None = None,
    crop_images: bool = True,
    force_recrop: bool = False,
    asset_dpi: int = 150,
    clear_existing: bool = True,
) -> VerifyResult:
    """Run deterministic Stage 3 verification and crop active image_ref assets to assets/."""
    ws.assets_dir.mkdir(parents=True, exist_ok=True)
    result = VerifyResult()

    if clear_existing and pages is None:
        for rid in VERIFY_RULE_IDS:
            ws.clear_qa_issues(rule_id=rid)

    all_pages = {p.global_page: p for p in ws.list_pages()}
    if pages is not None:
        target_pages = {int(p) for p in pages}
        records: list[ContentRecord] = []
        seen_ids: set[str] = set()
        for gp in sorted(target_pages):
            for rec in ws.query_records(global_page=gp, exclude_superseded=True):
                if rec.id not in seen_ids:
                    records.append(rec)
                    seen_ids.add(rec.id)
    else:
        records = ws.query_records(exclude_superseded=True)
        target_pages = {gp for gp, p in all_pages.items() if p.status in _VERIFIABLE_PAGE_STATUSES}

    native_cache: dict[int, str] = {}
    debug_cache: dict[int, dict[str, Any]] = {}

    def _get_native_text(gp: int) -> str:
        if gp not in native_cache:
            pr = all_pages.get(gp)
            txt = ""
            if pr and pr.text_path:
                tp = ws.resolve_relpath(pr.text_path)
                if tp.is_file():
                    txt = tp.read_text(encoding="utf-8")
            native_cache[gp] = txt
        return native_cache[gp]

    def _get_debug(gp: int) -> dict[str, Any]:
        if gp not in debug_cache:
            debug_cache[gp] = _load_page_debug(ws, gp)
        return debug_cache[gp]

    all_issues: list[QAIssue] = []
    updated_records: list[ContentRecord] = []
    record_reports: list[dict[str, Any]] = []
    page_states: dict[int, list[VerificationState]] = {gp: [] for gp in target_pages}

    for rec in records:
        result.records_checked += 1
        rec_issues: list[QAIssue] = []
        details: dict[str, Any] = {}

        checksum_ok = rec.verify_checksum()
        if not checksum_ok:
            rec_issues.append(
                QAIssue(
                    rule_id="VERIFY_CHECKSUM_MISMATCH",
                    severity=QASeverity.ERROR,
                    message=f"Checksum mismatch for '{rec.id}'.",
                    page_refs=rec.page_refs,
                    record_id=rec.id,
                    expected=rec.compute_expected_checksum(),
                    observed=rec.checksum,
                )
            )

        missing_pages = [gp for gp in rec.page_refs if gp not in all_pages]
        if missing_pages:
            rec_issues.append(
                QAIssue(
                    rule_id="VERIFY_PAGE_REF_MISSING",
                    severity=QASeverity.ERROR,
                    message=f"Record '{rec.id}' references missing page(s): {missing_pages}.",
                    page_refs=rec.page_refs,
                    record_id=rec.id,
                )
            )

        _check_empty_content(rec, rec_issues)

        combined_native = "\n".join(_get_native_text(gp) for gp in rec.page_refs if gp in all_pages)
        if rec.content_type in {
            ContentType.TEXT,
            ContentType.DEFINITION,
            ContentType.TABLE,
            ContentType.FORMULA,
            ContentType.EXERCISE,
            ContentType.DIAGRAM,
        }:
            details["text_grounding"] = _check_text_grounding(rec, combined_native, rec_issues)
        _check_numbers(rec, combined_native, rec_issues)

        if rec.content_type == ContentType.DIAGRAM:
            _check_diagram(rec, rec_issues)
        elif rec.content_type == ContentType.IMAGE_REF:
            details["image_asset"] = _check_and_crop_image(
                ws,
                rec,
                _get_debug(rec.page_refs[0]),
                crop_images=crop_images,
                force_recrop=force_recrop,
                asset_dpi=asset_dpi,
                checksum_ok=checksum_ok,
                issues=rec_issues,
                result=result,
            )

        severities = {iss.severity for iss in rec_issues}
        if QASeverity.ERROR in severities or QASeverity.CRITICAL in severities:
            new_state = VerificationState.FAILED
            result.failed_records += 1
        elif QASeverity.WARNING in severities:
            new_state = VerificationState.NEEDS_REVIEW
            result.needs_review_records += 1
        else:
            new_state = VerificationState.VERIFIED
            result.verified_records += 1

        rec.verification_state = new_state
        updated_records.append(rec)
        all_issues.extend(rec_issues)

        for gp in rec.page_refs:
            page_states.setdefault(gp, []).append(new_state)

        record_reports.append(
            {
                "id": rec.id,
                "page_refs": rec.page_refs,
                "content_type": rec.content_type.value,
                "verification_state": new_state.value,
                "asset_path": rec.payload.get("asset_path"),
                "details": details,
                "issue_rules": [i.rule_id for i in rec_issues],
            }
        )

    if updated_records:
        ws.upsert_records(updated_records)
    if all_issues:
        ws.add_qa_issues(all_issues)

    page_report: dict[str, str] = {}
    for gp in sorted(target_pages):
        pr = all_pages.get(gp)
        if pr is None or pr.status not in _VERIFIABLE_PAGE_STATUSES:
            continue
        states = page_states.get(gp, [])
        if any(s in {VerificationState.FAILED, VerificationState.NEEDS_REVIEW} for s in states):
            pr.status = PageStatus.QA_FLAGGED
            result.pages_qa_flagged += 1
        else:
            pr.status = PageStatus.VERIFIED
            result.pages_verified += 1
        ws.upsert_page(pr)
        page_report[str(gp)] = pr.status.value

    sev_counts = Counter(i.severity.value for i in all_issues)
    result.issues_total = len(all_issues)
    result.issues_by_severity = dict(sorted(sev_counts.items()))

    report_payload = {
        "summary": {
            "records_checked": result.records_checked,
            "verified_records": result.verified_records,
            "needs_review_records": result.needs_review_records,
            "failed_records": result.failed_records,
            "pages_verified": result.pages_verified,
            "pages_qa_flagged": result.pages_qa_flagged,
            "assets_cropped": result.assets_cropped,
            "assets_reused": result.assets_reused,
            "assets_skipped_cover": result.assets_skipped_cover,
            "issues_total": result.issues_total,
            "issues_by_severity": result.issues_by_severity,
        },
        "page_statuses": page_report,
        "records": record_reports,
        "issues": [i.to_dict() for i in all_issues],
    }
    report_path = ws.write_debug_json("verify_report", report_payload)
    result.report_path = ws.to_relpath(report_path)
    return result
