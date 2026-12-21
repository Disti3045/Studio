from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from .models import (
    ContentRecord,
    ContentType,
    NumberLocale,
    VerificationState,
)

_TYPE_PREFIX: dict[ContentType, str] = {
    ContentType.TEXT: "txt",
    ContentType.TABLE: "tbl",
    ContentType.EXERCISE: "exc",
    ContentType.FORMULA: "for",
    ContentType.DIAGRAM: "dgm",
    ContentType.GRAPH: "grp",
    ContentType.IMAGE_REF: "img",
    ContentType.DEFINITION: "def",
}

_VALID_CONTENT_TYPES = {ct.value for ct in ContentType}
_VALID_LOCALES = {loc.value for loc in NumberLocale}
_VALID_LIST_STYLES = {"ordered", "unordered"}
_VALID_EDGE_DIRECTIONS = {"forward", "bidirectional", "undirected"}
_VALID_EDGE_STYLES = {"solid", "dashed", "dotted"}

_APOSTROPHE_TRANS = str.maketrans({
    "\u2018": "'",
    "\u2019": "'",
    "\u201b": "'",
    "\u02bc": "'",
    "\u2032": "'",
})
_MERMAID_SPACE_BRACKET_RE = re.compile(r'\b[A-Za-z0-9_]+\s+\["')
_MERMAID_HEADER_RE = re.compile(
    r"^(?:flowchart|graph|sequenceDiagram|classDiagram|stateDiagram(?:-v2)?|"
    r"erDiagram|gantt|pie|mindmap|timeline|gitGraph|journey|quadrantChart|"
    r"requirementDiagram|C4\w+|xychart-beta|block-beta)\b",
    re.IGNORECASE,
)

_CODE_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*\n?(.*?)\n?\s*```\s*$", re.DOTALL | re.IGNORECASE)

_EN_BOTH_RE = re.compile(r"(?<!\d)\d{1,3}(?:,\d{3})+\.\d+(?!\d)")
_IT_BOTH_RE = re.compile(r"(?<!\d)\d{1,3}(?:\.\d{3})+,\d+(?!\d)")
_EN_THOUSANDS_RE = re.compile(r"(?<!\d)\d{1,3}(?:,\d{3})+(?!\d)")
_IT_THOUSANDS_RE = re.compile(r"(?<!\d)\d{1,3}(?:\.\d{3})+(?!\d)")
_IT_DECIMAL_RE = re.compile(r"(?<!\d)\d+,\d+(?!\d)")
_EN_DECIMAL_RE = re.compile(r"(?<!\d)\d+\.\d+(?!\d)")

EXTRACTION_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "page_language": {"type": "string"},
        "slide_title": {"type": ["string", "null"]},
        "page_summary": {"type": "string"},
        "is_blank_or_cover": {"type": "boolean"},
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "content_type": {"type": "string", "enum": sorted(_VALID_CONTENT_TYPES)},
                    "page_refs": {"type": "array", "items": {"type": "integer"}},
                    "raw_content": {"type": "string"},
                    "number_locale": {"type": "string", "enum": sorted(_VALID_LOCALES)},
                    "references": {"type": "array", "items": {"type": "string"}},
                    "payload_json": {
                        "type": "string",
                        "description": "JSON-encoded object matching the content_type schema.",
                    },
                },
                "required": [
                    "content_type",
                    "page_refs",
                    "raw_content",
                    "number_locale",
                    "references",
                    "payload_json",
                ],
            },
        },
    },
    "required": [
        "page_language",
        "slide_title",
        "page_summary",
        "is_blank_or_cover",
        "items",
    ],
}

EXTRACTION_SYSTEM_PROMPT = """You are a high-precision academic slide and document extraction engine.
Return ONLY valid JSON matching the requested schema. No commentary, no markdown fences.

Core fidelity rules:
1. GLOBAL PAGE NUMBERS ONLY: Always put the provided `GLOBAL_PDF_PAGE` integer in `page_refs`. Never use footer/header slide numbers in `page_refs` (store printed slide labels only inside `payload_json` as `printed_page_label`).
2. VERBATIM NUMBERS, LOCALE & PUNCTUATION: Copy every digit, decimal separator, thousands separator, currency sign, percentage, and unit EXACTLY as printed. Never convert `.` to `,` or vice versa during extraction. Use straight ASCII apostrophes (`'`) instead of curly apostrophes (`’`/`‘`). Tag `number_locale` accurately: `"en"` (e.g. `1,001,874` or `13.5%`), `"it"` (e.g. `1.001.874` or `13,5%`), `"mixed"`, or `"unknown"` (when no formatted numbers appear).
3. IMAGE + NATIVE TEXT CROSS-CHECK: You receive both the rendered slide image AND native extracted PDF text (when available). Use the image for layout, tables, diagrams, charts, arrows, colors, superscripts/subscripts, and text embedded inside images. Cross-check every digit, symbol, and label against the native PDF text to prevent OCR errors or truncation.
4. COMPLETE COVERAGE & SLIDE TITLE: Extract every meaningful element on the page—never drop headings, footnotes, units, inequalities (`<`, `<=`, `>`, `>=`), table cells, or formulas. Always capture the visible main slide title in top-level `slide_title` (exclude repeated running headers, institutional watermarks, dates, and page numbers). Do NOT solve or alter exercises beyond what is printed on the page. Do NOT invent missing links, rows, or values.
5. TYPED `payload_json`: Encode a JSON object string whose keys match `content_type`. Include `"slide_title"` (matching top-level `slide_title`, or null) and `"printed_page_label"` (the provided `PRINTED_SLIDE_LABEL`, or null) inside EVERY item's `payload_json`:
   - `text`: {"heading": str|null, "body": str, "bullets": [str], "list_style": "ordered"|"unordered"|null, "slide_title": str|null, "printed_page_label": str|null} (set `list_style` to `"ordered"` for numbered/lettered lists, `"unordered"` for bulleted lists, or `null` when `bullets` is empty; do not duplicate list markers inside `bullets`, while preserving numbering in `raw_content`).
   - `definition`: {"term": str, "definition": str, "aliases": [str], "slide_title": str|null, "printed_page_label": str|null}
   - `table`: {"title": str|null, "headers": [str], "rows": [[str]], "footnotes": [str], "slide_title": str|null, "printed_page_label": str|null}
   - `formula`: {"name": str|null, "expression": str, "variables": {sym: desc}, "units": str|null, "slide_title": str|null, "printed_page_label": str|null}
   - `exercise`: {"title": str|null, "given": object|array, "steps": [str], "formulas": [str], "results": object|array, "units": str|null, "slide_title": str|null, "printed_page_label": str|null}
   - `diagram`: {"title": str|null, "diagram_kind": str, "nodes": [{"id": str, "label": str, "annotation": str|null}], "edges": [{"from": str, "to": str, "label": str, "direction": "forward"|"bidirectional"|"undirected", "style": "solid"|"dashed"|"dotted"}], "mermaid_hint": str|null, "slide_title": str|null, "printed_page_label": str|null}
     Diagram fidelity rules:
     * Outer/icon captions: When unlinked outer captions or decorative icons label core nodes (e.g., captions beside triangle vertices), handle ALL such pairs uniformly: keep the core term in `label` and place the outer caption in that node's `annotation` (or `null` if none). Do NOT turn an unlinked caption into a separate node and do NOT invent an edge to it.
     * Edge semantics: Set `direction` to `"forward"` (single arrowhead `from` -> `to`), `"bidirectional"` (double-headed arrow), or `"undirected"` (plain line without arrowheads). Set `style` to `"solid"`, `"dashed"`, or `"dotted"` matching the rendered connector.
     * `mermaid_hint`: Start with a Mermaid header line (e.g. `flowchart TD`). Reflect exact direction and style (`-->`, `<-->`, `---`, `-.->`, `<-.->`, `-.-`). Never put spaces between a node ID and `[` (write `node_id["Label"]`). ALWAYS wrap every node label and subgraph title in double quotes `["..."]`. Never use LaTeX (`$...$`) inside Mermaid labels. Include non-null node annotations in parentheses inside the quoted label (e.g. `qualita["Qualità (Obiettivo)"]`).
   - `graph`: {"title": str|null, "graph_kind": str, "axes": {"x": str|null, "y": str|null}, "series": object, "annotations": [str], "slide_title": str|null, "printed_page_label": str|null}
   - `image_ref`: {"caption": str, "reason": str, "candidate_id": str|null, "bbox": [x0, y0, x1, y1]|null, "slide_title": str|null, "printed_page_label": str|null} (emit ONE separate `image_ref` per distinct photo, complex illustration, or chart that cannot be captured losslessly as text/table/diagram; do NOT merge separate photos into one `image_ref`. When `IMAGE_CANDIDATES` are provided and a labeled overlay copy is attached as Image 2, match each emitted visual to its exact box label and set `candidate_id` e.g. `"c1"` so exact PDF coordinates are filled automatically; leave `candidate_id` null and estimate tight `[x0, y0, x1, y1]` floats in 0..1 only if no candidate box matches a real figure.)
6. CROSS-REFERENCES: Use `references` to list explicit pointers printed on the slide (e.g. "CV", "SV", "Tabella 2", "Slide 34") or empty list `[]`.
7. NO FABRICATION: If a slide is blank, decorative, or a bare title cover, set `is_blank_or_cover: true` and still extract any title/text item present.
"""


class SchemaValidationError(ValueError):
    """Raised when an LLM extraction response violates the JSON contract."""


def strip_code_fences(raw_text: str) -> str:
    text = raw_text.strip()
    m = _CODE_FENCE_RE.match(text)
    return m.group(1).strip() if m else text


def detect_number_locale(text: str) -> NumberLocale:
    if not text:
        return NumberLocale.UNKNOWN

    en_hits = 0
    it_hits = 0
    cleaned = text

    if _EN_BOTH_RE.search(cleaned):
        en_hits += 2
        cleaned = _EN_BOTH_RE.sub(" ", cleaned)
    if _IT_BOTH_RE.search(cleaned):
        it_hits += 2
        cleaned = _IT_BOTH_RE.sub(" ", cleaned)

    # Strip matched thousands tokens before checking single-separator decimals
    # so "1,001,874" is not miscounted as IT decimal "1,001".
    if _EN_THOUSANDS_RE.search(cleaned):
        en_hits += 1
        cleaned = _EN_THOUSANDS_RE.sub(" ", cleaned)
    if _IT_THOUSANDS_RE.search(cleaned):
        it_hits += 1
        cleaned = _IT_THOUSANDS_RE.sub(" ", cleaned)

    if _IT_DECIMAL_RE.search(cleaned):
        it_hits += 1
    if _EN_DECIMAL_RE.search(cleaned):
        en_hits += 1

    if en_hits > 0 and it_hits > 0:
        return NumberLocale.MIXED
    if en_hits > 0:
        return NumberLocale.EN
    if it_hits > 0:
        return NumberLocale.IT
    return NumberLocale.UNKNOWN


def build_page_user_prompt(
    *,
    global_page: int,
    total_pages: int,
    printed_page_label: str | None,
    native_text: str,
    default_locale: NumberLocale = NumberLocale.UNKNOWN,
    image_candidates: list[dict[str, Any]] | None = None,
) -> str:
    label_str = printed_page_label if printed_page_label else "none"
    native_block = native_text.strip() if native_text and native_text.strip() else "[NO NATIVE TEXT LAYER - RELY ON IMAGE]"
    locale_hint = (
        f"Expected document locale hint (override if this page clearly differs): {default_locale.value}"
        if default_locale != NumberLocale.UNKNOWN
        else "Detect number_locale directly from what is printed on this page."
    )
    return (
        f"GLOBAL_PDF_PAGE: {global_page}\n"
        f"TOTAL_PDF_PAGES: {total_pages}\n"
        f"PRINTED_SLIDE_LABEL: {label_str}\n"
        f"LOCALE_HINT: {locale_hint}\n\n"
        + (
            "ATTACHED_IMAGES:\n"
            "- Image 1: clean slide image (use for reading text, numbers, diagrams, and deciding which figures merit image_ref).\n"
            "- Image 2: labeled candidate overlay copy showing embedded raster boxes (c1, c2, ...). Use Image 2 ONLY to pick candidate_id for each image_ref.\n"
            "IMAGE_CANDIDATES_START\n"
            + "\n".join(
                f"- {c['id']}: bbox={c['bbox']} size={c['width_px']}x{c['height_px']}px"
                for c in image_candidates
            )
            + "\nIMAGE_CANDIDATES_END\n\n"
            if image_candidates
            else ""
        )
        + f"NATIVE_PDF_TEXT_START\n{native_block}\nNATIVE_PDF_TEXT_END\n\n"
        "Extract all content from the attached page image and native PDF text into the JSON schema. "
        "Remember: copy numbers verbatim without converting separators, use straight ASCII apostrophes ('), "
        "populate slide_title (and copy slide_title + printed_page_label into every item payload_json), "
        "preserve diagram node annotations and edge direction/style when diagrams appear, and set page_refs to "
        f"[{global_page}]."
    )


@dataclass
class ExtractedItem:
    content_type: ContentType
    page_refs: list[int]
    raw_content: str
    payload: dict[str, Any]
    number_locale: NumberLocale
    references: list[str] = field(default_factory=list)


@dataclass
class PageExtractionResult:
    page_language: str
    slide_title: str | None
    page_summary: str
    is_blank_or_cover: bool
    items: list[ExtractedItem]
    warnings: list[str] = field(default_factory=list)


def _parse_payload_field(raw_item: dict[str, Any], idx: int) -> dict[str, Any]:
    if "payload_json" in raw_item:
        val = raw_item["payload_json"]
        if isinstance(val, dict):
            return dict(val)
        if isinstance(val, str):
            stripped = val.strip()
            if not stripped:
                return {}
            try:
                parsed = json.loads(strip_code_fences(stripped))
            except json.JSONDecodeError as exc:
                raise SchemaValidationError(f"items[{idx}].payload_json is invalid JSON: {exc}") from exc
            if not isinstance(parsed, dict):
                raise SchemaValidationError(
                    f"items[{idx}].payload_json must decode to a JSON object, got {type(parsed).__name__}"
                )
            return parsed
        raise SchemaValidationError(f"items[{idx}].payload_json must be str or dict, got {type(val).__name__}")

    if "payload" in raw_item:
        val = raw_item["payload"]
        if isinstance(val, dict):
            return dict(val)
        raise SchemaValidationError(f"items[{idx}].payload must be a JSON object, got {type(val).__name__}")

    return {}


def _normalize_apostrophes(value: Any) -> Any:
    if isinstance(value, str):
        return value.translate(_APOSTROPHE_TRANS)
    if isinstance(value, list):
        return [_normalize_apostrophes(item) for item in value]
    if isinstance(value, dict):
        return {k: _normalize_apostrophes(v) for k, v in value.items()}
    return value


def _clean_opt_str(value: Any) -> str | None:
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned if cleaned else None
    return None


def _normalize_text_payload(payload: dict[str, Any], idx: int, warnings: list[str]) -> None:
    bullets = payload.get("bullets")
    has_bullets = isinstance(bullets, list) and len(bullets) > 0
    if not has_bullets:
        payload["list_style"] = None
        return
    raw_style = payload.get("list_style")
    if raw_style is None:
        payload["list_style"] = None
        warnings.append(f"items[{idx}]: text has bullets but missing list_style")
    elif isinstance(raw_style, str) and raw_style.strip().lower() in _VALID_LIST_STYLES:
        payload["list_style"] = raw_style.strip().lower()
    else:
        warnings.append(f"items[{idx}]: invalid list_style {raw_style!r}, set to null")
        payload["list_style"] = None


def _normalize_diagram_payload(payload: dict[str, Any], idx: int, warnings: list[str]) -> None:
    nodes = payload.get("nodes")
    if isinstance(nodes, list):
        for n_idx, node in enumerate(nodes):
            if not isinstance(node, dict):
                warnings.append(f"items[{idx}]: diagram nodes[{n_idx}] is not an object")
                continue
            node["annotation"] = _clean_opt_str(node.get("annotation"))

    edges = payload.get("edges")
    if isinstance(edges, list):
        for e_idx, edge in enumerate(edges):
            if not isinstance(edge, dict):
                warnings.append(f"items[{idx}]: diagram edges[{e_idx}] is not an object")
                continue
            raw_dir = edge.get("direction")
            if isinstance(raw_dir, str) and raw_dir.strip().lower() in _VALID_EDGE_DIRECTIONS:
                edge["direction"] = raw_dir.strip().lower()
            else:
                reason = f"invalid direction {raw_dir!r}" if raw_dir is not None else "missing direction"
                warnings.append(f"items[{idx}]: edges[{e_idx}] {reason}, defaulted to 'forward'")
                edge["direction"] = "forward"

            raw_style = edge.get("style")
            if isinstance(raw_style, str) and raw_style.strip().lower() in _VALID_EDGE_STYLES:
                edge["style"] = raw_style.strip().lower()
            else:
                reason = f"invalid style {raw_style!r}" if raw_style is not None else "missing style"
                warnings.append(f"items[{idx}]: edges[{e_idx}] {reason}, defaulted to 'solid'")
                edge["style"] = "solid"

    hint = payload.get("mermaid_hint")
    if isinstance(hint, str) and hint.strip():
        cleaned_hint = hint.strip()
        first_content = next(
            (ln.strip() for ln in cleaned_hint.splitlines() if ln.strip() and not ln.strip().startswith("%%")),
            "",
        )
        if first_content and not _MERMAID_HEADER_RE.match(first_content):
            cleaned_hint = f"flowchart TD\n{cleaned_hint}"
            warnings.append(f"items[{idx}]: diagram mermaid_hint missing header, prepended 'flowchart TD'")
        payload["mermaid_hint"] = cleaned_hint
        hint = cleaned_hint
        if "$" in hint:
            warnings.append(f"items[{idx}]: diagram mermaid_hint contains '$' (LaTeX forbidden in Mermaid)")
        for line in hint.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("%%") or stripped.lower().startswith("subgraph "):
                continue
            if _MERMAID_SPACE_BRACKET_RE.search(stripped):
                warnings.append(f"items[{idx}]: diagram mermaid_hint has space before '[': {stripped!r}")
                break


def parse_and_validate_extraction(
    raw_text: str,
    *,
    allowed_pages: list[int],
    default_page: int,
    printed_page_label: str | None = None,
    image_candidates: dict[str, list[float]] | None = None,
) -> PageExtractionResult:
    if not allowed_pages:
        raise ValueError("allowed_pages must be non-empty")
    allowed_set = {int(p) for p in allowed_pages}

    cleaned = strip_code_fences(raw_text)
    if not cleaned:
        raise SchemaValidationError("Empty model response")

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise SchemaValidationError(f"Model output is not valid JSON: {exc}") from exc

    if not isinstance(data, dict):
        raise SchemaValidationError(f"Top-level JSON must be an object, got {type(data).__name__}")

    raw_items = data.get("items")
    if not isinstance(raw_items, list):
        raise SchemaValidationError("Missing or non-list 'items' field")

    page_language = str(data.get("page_language") or "unknown").strip() or "unknown"
    raw_title = data.get("slide_title")
    slide_title = _normalize_apostrophes(raw_title.strip()) if isinstance(raw_title, str) and raw_title.strip() else None
    page_summary = _normalize_apostrophes(str(data.get("page_summary") or "").strip())
    norm_page_label = _clean_opt_str(_normalize_apostrophes(printed_page_label))
    is_blank_or_cover = bool(data.get("is_blank_or_cover", False))

    items: list[ExtractedItem] = []
    warnings: list[str] = []

    for idx, raw_item in enumerate(raw_items):
        if not isinstance(raw_item, dict):
            raise SchemaValidationError(f"items[{idx}] must be an object")

        raw_ct = raw_item.get("content_type")
        if raw_ct not in _VALID_CONTENT_TYPES:
            raise SchemaValidationError(
                f"items[{idx}].content_type invalid: {raw_ct!r} (expected one of {sorted(_VALID_CONTENT_TYPES)})"
            )
        ct = ContentType(raw_ct)

        raw_refs = raw_item.get("page_refs")
        if not isinstance(raw_refs, list) or not raw_refs:
            page_refs = [int(default_page)]
            warnings.append(f"items[{idx}]: missing page_refs, defaulted to [{default_page}]")
        else:
            parsed_refs: list[int] = []
            for r in raw_refs:
                if isinstance(r, bool) or not isinstance(r, int):
                    raise SchemaValidationError(f"items[{idx}].page_refs contains non-integer: {r!r}")
                if r not in allowed_set:
                    warnings.append(
                        f"items[{idx}]: rejected out-of-scope page_ref {r} (allowed={sorted(allowed_set)})"
                    )
                    continue
                parsed_refs.append(r)
            if not parsed_refs:
                page_refs = [int(default_page)]
                warnings.append(f"items[{idx}]: no valid page_refs remained, defaulted to [{default_page}]")
            else:
                page_refs = sorted(set(parsed_refs))

        raw_content = raw_item.get("raw_content")
        if not isinstance(raw_content, str):
            raise SchemaValidationError(f"items[{idx}].raw_content must be a string")

        raw_content = _normalize_apostrophes(raw_content)
        payload = _normalize_apostrophes(_parse_payload_field(raw_item, idx))

        item_title = _clean_opt_str(payload.get("slide_title"))
        payload["slide_title"] = item_title if item_title is not None else slide_title

        item_label = _clean_opt_str(payload.get("printed_page_label"))
        if item_label is not None:
            payload["printed_page_label"] = item_label
        elif norm_page_label is not None:
            payload["printed_page_label"] = norm_page_label
        else:
            payload["printed_page_label"] = None

        if ct == ContentType.TEXT:
            _normalize_text_payload(payload, idx, warnings)
        elif ct == ContentType.DIAGRAM:
            _normalize_diagram_payload(payload, idx, warnings)
        elif ct == ContentType.IMAGE_REF:
            cand_lookup = {k.lower(): v for k, v in image_candidates.items()} if image_candidates else {}
            raw_cid = _clean_opt_str(payload.get("candidate_id"))
            resolved_from_candidate = False
            if raw_cid is not None:
                norm_cid = raw_cid.lower()
                if cand_lookup:
                    if norm_cid in cand_lookup:
                        payload["candidate_id"] = norm_cid
                        payload["bbox"] = [round(float(v), 4) for v in cand_lookup[norm_cid]]
                        resolved_from_candidate = True
                    else:
                        warnings.append(
                            f"items[{idx}]: unknown image_ref candidate_id {raw_cid!r}, kept model bbox"
                        )
                        payload["candidate_id"] = None
                else:
                    payload["candidate_id"] = norm_cid
            else:
                payload["candidate_id"] = None

            if not resolved_from_candidate:
                bbox = payload.get("bbox")
                if bbox is not None:
                    valid_bbox = (
                        isinstance(bbox, list)
                        and len(bbox) == 4
                        and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in bbox)
                        and 0.0 <= float(bbox[0]) < float(bbox[2]) <= 1.0
                        and 0.0 <= float(bbox[1]) < float(bbox[3]) <= 1.0
                    )
                    if not valid_bbox:
                        warnings.append(f"items[{idx}]: dropped invalid image_ref bbox {bbox!r}")
                        payload["bbox"] = None

        raw_loc = raw_item.get("number_locale", NumberLocale.UNKNOWN.value)
        if raw_loc not in _VALID_LOCALES:
            warnings.append(f"items[{idx}]: unknown locale {raw_loc!r}, set to 'unknown'")
            locale = NumberLocale.UNKNOWN
        else:
            locale = NumberLocale(raw_loc)

        if locale == NumberLocale.UNKNOWN:
            detected = detect_number_locale(raw_content)
            if detected != NumberLocale.UNKNOWN:
                locale = detected

        raw_cross = raw_item.get("references", [])
        if not isinstance(raw_cross, list):
            warnings.append(f"items[{idx}]: non-list references replaced with []")
            references: list[str] = []
        else:
            references = sorted({_normalize_apostrophes(str(x).strip()) for x in raw_cross if str(x).strip()})

        items.append(
            ExtractedItem(
                content_type=ct,
                page_refs=page_refs,
                raw_content=raw_content,
                payload=payload,
                number_locale=locale,
                references=references,
            )
        )

    return PageExtractionResult(
        page_language=page_language,
        slide_title=slide_title,
        page_summary=page_summary,
        is_blank_or_cover=is_blank_or_cover,
        items=items,
        warnings=warnings,
    )


def to_content_records(
    extraction: PageExtractionResult,
    *,
    anchor_page: int,
    extraction_pass: str = "extract",
) -> list[ContentRecord]:
    counters: dict[str, int] = {}
    records: list[ContentRecord] = []

    for item in extraction.items:
        prefix = _TYPE_PREFIX[item.content_type]
        seq = counters.get(prefix, 0) + 1
        counters[prefix] = seq
        rec_id = f"p{int(anchor_page):04d}_{prefix}_{seq:02d}"
        records.append(
            ContentRecord(
                id=rec_id,
                page_refs=item.page_refs,
                content_type=item.content_type,
                raw_content=item.raw_content,
                payload=item.payload,
                verification_state=VerificationState.UNVERIFIED,
                number_locale=item.number_locale,
                references=item.references,
                extraction_pass=extraction_pass,
            )
        )
    return records
