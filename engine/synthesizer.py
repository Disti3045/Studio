from __future__ import annotations

import json
import os
import re
import tempfile
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .models import ContentRecord, ContentType, PageStatus
from .workspace import Workspace

_SYNTHESIZABLE_PAGE_STATUSES = {PageStatus.VERIFIED, PageStatus.SYNTHESIZED}

_LATIN = "A-Za-z\u00c0-\u024f"
_BULLET_CHARS = "-\u2022\u2013\u2014*"
_APOSTROPHE_TRANS = str.maketrans({
    "\u2018": "'",
    "\u2019": "'",
    "\u201b": "'",
    "\u02bc": "'",
    "\u2032": "'",
})
_LIST_PREFIX_RE = re.compile(
    rf"^\s*(?:\d+[.)]|[A-Za-z][.)]|[{_BULLET_CHARS}])\s+",
    re.MULTILINE,
)
_LIST_ITEM_STRIP_RE = re.compile(rf"^\s*(?:\d+[.)]|[{_BULLET_CHARS}])\s+")
_NUMBER_RE = re.compile(rf"(?<![0-9{_LATIN}])[-+]?\d+(?:[.,]\d+)*(?![0-9{_LATIN}])")

_IMAGE_LINK_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
_IMAGE_NEEDED_RE = re.compile(r"^>\s*\*\*\[IMAGE NEEDED\b", re.IGNORECASE)
_MERMAID_FENCE_RE = re.compile(r"```mermaid[ \t]*\n(.*?)```", re.DOTALL | re.IGNORECASE)
_MERMAID_HEADER_RE = re.compile(
    r"^(?:flowchart|graph|sequenceDiagram|classDiagram|stateDiagram(?:-v2)?|"
    r"erDiagram|gantt|pie|mindmap|timeline|gitGraph|journey|quadrantChart|"
    r"requirementDiagram|C4\w+|xychart-beta|block-beta)\b",
    re.IGNORECASE,
)
_MERMAID_SPACE_BRACKET_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*[ \t]+\[")
_TOP_LEVEL_INDENTED_BULLET_RE = re.compile(r"^ {4,}(?:[*+-]|\d+\.)\s+")

_DIRECTION_IT = {
    "bidirectional": "bidirezionale",
    "forward": "direzionale",
    "undirected": "non orientata",
}
_STYLE_IT = {
    "solid": "linea continua",
    "dashed": "linea tratteggiata",
    "dotted": "linea punteggiata",
}


@dataclass
class SynthesizeResult:
    md_path: str
    title: str
    records_included: int = 0
    records_skipped_cover: int = 0
    images_embedded: int = 0
    images_needed_fallback: int = 0
    diagrams_rendered: int = 0
    pages_synthesized: int = 0
    audit_ok: bool = True
    audit_issues: list[str] = field(default_factory=list)
    report_path: str = ""


@dataclass
class PdfExportResult:
    md_path: str
    pdf_path: str
    title: str
    size_bytes: int = 0
    mermaid_warnings: int = 0
    messages: list[str] = field(default_factory=list)


def _s(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def _norm(text: str) -> str:
    s = unicodedata.normalize("NFKC", text or "").translate(_APOSTROPHE_TRANS)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def _extract_numbers(text: str) -> list[str]:
    s = unicodedata.normalize("NFKC", text or "").translate(_APOSTROPHE_TRANS)
    s = _LIST_PREFIX_RE.sub("", s)
    return _NUMBER_RE.findall(s)


def _derive_doc_title(ws: Workspace, explicit_title: str | None = None) -> str:
    if explicit_title and explicit_title.strip():
        return explicit_title.strip()
    stem = Path(ws.manifest.source_pdf_path).stem
    cleaned = stem.replace("_", " ").strip()
    return cleaned or ws.manifest.run_id


def _load_page_debug(ws: Workspace, global_page: int) -> dict[str, Any]:
    dbg_path = ws.debug_dir / f"extract_p{int(global_page):04d}.json"
    if not dbg_path.is_file():
        return {}
    try:
        data = json.loads(dbg_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _escape_md_cell(value: Any) -> str:
    return _s(value).replace("\n", "<br/>").replace("|", r"\|")


def _escape_alt(text: str) -> str:
    return re.sub(r"\s+", " ", text).replace("[", "(").replace("]", ")").strip()


def _ensure_mermaid_header(hint: str) -> str:
    cleaned = hint.replace("\r\n", "\n").replace("\r", "\n").strip()
    first_content = next(
        (ln.strip() for ln in cleaned.splitlines() if ln.strip() and not ln.strip().startswith("%%")),
        "",
    )
    if first_content and not _MERMAID_HEADER_RE.match(first_content):
        cleaned = f"flowchart TD\n{cleaned}"
    return cleaned


def _sanitize_mermaid(hint: str) -> str:
    prepared = _ensure_mermaid_header(hint)
    try:
        import convert_mdpdf  # type: ignore[import-not-found]
    except ImportError:
        return prepared
    return convert_mdpdf.sanitize_mermaid_source(prepared)


def _render_text(rec: ContentRecord) -> str:
    p = rec.payload or {}
    parts: list[str] = []
    heading = _s(p.get("heading"))
    body = _s(p.get("body"))
    bullets = [b for b in (p.get("bullets") or []) if _s(b)]
    list_style = _s(p.get("list_style")).lower()

    if heading:
        parts.append(f"**{heading}**")

    if body:
        if bullets:
            bullet_norms = {_norm(_LIST_ITEM_STRIP_RE.sub("", _s(b))) for b in bullets}
            kept_lines = [
                ln.strip()
                for ln in body.splitlines()
                if ln.strip()
                and _norm(_LIST_ITEM_STRIP_RE.sub("", ln.strip())) not in bullet_norms
            ]
            if kept_lines:
                parts.append("\n".join(kept_lines))
        else:
            parts.append(body)

    if bullets:
        lines: list[str] = []
        for idx, item in enumerate(bullets, start=1):
            clean_item = _LIST_ITEM_STRIP_RE.sub("", _s(item)).strip()
            prefix = f"{idx}. " if list_style == "ordered" else "* "
            lines.append(f"{prefix}{clean_item}")
        parts.append("\n".join(lines))

    if not parts and rec.raw_content.strip():
        parts.append(rec.raw_content.strip())

    return "\n\n".join(parts)


def _render_definition(rec: ContentRecord) -> str:
    p = rec.payload or {}
    term = _s(p.get("term"))
    defn = _s(p.get("definition"))
    body = defn if (term and defn) else rec.raw_content.strip()
    body_norm = _norm(body)
    refs = [_s(r) for r in rec.references if _s(r) and f"({_norm(_s(r))})" not in body_norm]
    ref_suffix = ""
    if refs:
        label = "Fonte" if len(refs) == 1 else "Fonti"
        ref_suffix = f" *({label}: {', '.join(refs)})*"

    if term and defn:
        return f"* **{term}:** {defn}{ref_suffix}"
    return f"* {body}{ref_suffix}" if body else ""


def _render_diagram(rec: ContentRecord, slide_title: str) -> tuple[str, bool]:
    p = rec.payload or {}
    parts: list[str] = []
    has_mermaid = False

    title = _s(p.get("title"))
    if title and _norm(title) != _norm(slide_title):
        parts.append(f"**Diagramma: {title}**")

    hint = _s(p.get("mermaid_hint"))
    if hint:
        sanitized = _sanitize_mermaid(hint)
        parts.append(f"```mermaid\n{sanitized}\n```")
        has_mermaid = True

    nodes = p.get("nodes") if isinstance(p.get("nodes"), list) else []
    edges = p.get("edges") if isinstance(p.get("edges"), list) else []
    node_display: dict[str, str] = {}

    if nodes:
        node_lines = []
        for node in nodes:
            if not isinstance(node, dict):
                continue
            nid = _s(node.get("id"))
            label = _s(node.get("label")) or nid
            ann = _s(node.get("annotation"))
            disp = f"**{label}** *({ann})*" if ann else f"**{label}**"
            if nid:
                node_display[nid] = disp
            node_lines.append(f"* {disp}")
        if node_lines:
            parts.append("**Elementi del diagramma:**")
            parts.append("\n".join(node_lines))

    if edges:
        edge_lines = []
        for edge in edges:
            if not isinstance(edge, dict):
                continue
            src_id = _s(edge.get("from"))
            dst_id = _s(edge.get("to"))
            src_disp = node_display.get(src_id, f"**{src_id}**")
            dst_disp = node_display.get(dst_id, f"**{dst_id}**")
            direction = _s(edge.get("direction")).lower()
            style = _s(edge.get("style")).lower()
            lbl = _s(edge.get("label"))
            arrow = "\u2194" if direction == "bidirectional" else ("\u2192" if direction == "forward" else "\u2014")
            meta_bits = [
                _DIRECTION_IT.get(direction, direction) if direction else "",
                _STYLE_IT.get(style, style) if style else "",
                f"etichetta: {lbl}" if lbl else "",
            ]
            meta = ", ".join(b for b in meta_bits if b)
            suffix = f" ({meta})" if meta else ""
            edge_lines.append(f"* {src_disp} {arrow} {dst_disp}{suffix}")
        if edge_lines:
            parts.append("**Relazioni:**")
            parts.append("\n".join(edge_lines))

    if not parts and rec.raw_content.strip():
        parts.append(rec.raw_content.strip())

    return "\n\n".join(parts), has_mermaid


def _render_table(rec: ContentRecord) -> str:
    p = rec.payload or {}
    parts: list[str] = []
    caption = _s(p.get("title") or p.get("caption"))
    if caption:
        parts.append(f"**{caption}**")

    headers = p.get("headers") if isinstance(p.get("headers"), list) else []
    rows = p.get("rows") if isinstance(p.get("rows"), list) else []
    if rows:
        if not headers and isinstance(rows[0], dict):
            headers = list(rows[0].keys())
        if headers:
            hdr_line = "| " + " | ".join(_escape_md_cell(h) for h in headers) + " |"
            sep_line = "| " + " | ".join("---" for _ in headers) + " |"
            body_lines = []
            for row in rows:
                if isinstance(row, dict):
                    cells = [_escape_md_cell(row.get(h, "")) for h in headers]
                elif isinstance(row, list):
                    padded = list(row) + [""] * max(0, len(headers) - len(row))
                    cells = [_escape_md_cell(c) for c in padded[: len(headers)]]
                else:
                    cells = [_escape_md_cell(row)] + [""] * (len(headers) - 1)
                body_lines.append("| " + " | ".join(cells) + " |")
            parts.append("\n".join([hdr_line, sep_line, *body_lines]))
        else:
            parts.append(rec.raw_content.strip())
    elif rec.raw_content.strip():
        parts.append(rec.raw_content.strip())

    notes = _s(p.get("notes"))
    if notes:
        parts.append(notes)
    return "\n\n".join(parts)


def _render_formula(rec: ContentRecord) -> str:
    p = rec.payload or {}
    parts: list[str] = []
    title = _s(p.get("name") or p.get("title"))
    if title:
        parts.append(f"**{title}**")
    expr = _s(p.get("expression"))
    if expr:
        expr = expr.strip("$").strip()
        parts.append(f"$$\n{expr}\n$$")
    elif rec.raw_content.strip():
        parts.append(rec.raw_content.strip())

    variables = p.get("variables")
    if isinstance(variables, list) and variables:
        var_lines = []
        for v in variables:
            if isinstance(v, dict):
                sym = _s(v.get("symbol") or v.get("name"))
                desc = _s(v.get("description") or v.get("meaning"))
                if sym or desc:
                    var_lines.append(f"* **{sym}:** {desc}" if sym and desc else f"* {sym or desc}")
            elif _s(v):
                var_lines.append(f"* {_s(v)}")
        if var_lines:
            parts.append("\n".join(var_lines))
    elif isinstance(variables, dict) and variables:
        parts.append("\n".join(f"* **{k}:** {_s(v)}" for k, v in variables.items()))

    return "\n\n".join(parts)


def _render_exercise(rec: ContentRecord) -> str:
    p = rec.payload or {}
    parts: list[str] = []
    title = _s(p.get("title") or p.get("label"))
    if title:
        parts.append(f"**Esercizio: {title}**")
    if rec.raw_content.strip():
        parts.append(rec.raw_content.strip())
    for key, label in (("statement", "Traccia"), ("solution", "Soluzione")):
        val = _s(p.get(key))
        if val and _norm(val) not in _norm(rec.raw_content):
            parts.append(f"**{label}:**\n\n{val}")
    steps = p.get("steps")
    if isinstance(steps, list) and steps:
        parts.append("\n".join(f"{i}. {_s(st)}" for i, st in enumerate(steps, start=1) if _s(st)))
    return "\n\n".join(parts)


def _render_image_ref(
    rec: ContentRecord,
    ws: Workspace,
    md_dir: Path,
) -> tuple[str, bool]:
    p = rec.payload or {}
    page = rec.page_refs[0]
    caption = _s(p.get("caption")) or _s(rec.raw_content) or f"Figura pagina {page}"
    asset_path = _s(p.get("asset_path"))
    if asset_path:
        abs_asset = ws.resolve_relpath(asset_path)
        if abs_asset.is_file():
            rel = os.path.relpath(abs_asset, md_dir).replace("\\", "/")
            return f"![{_escape_alt(caption)}]({rel})\n\n*Figura (Pagina {page}): {caption}*", True
    return f"> **[IMAGE NEEDED - Page {page}: {caption}]**", False


def _render_graph(
    rec: ContentRecord,
    ws: Workspace,
    md_dir: Path,
) -> tuple[str, bool | None]:
    p = rec.payload or {}
    parts: list[str] = []
    title = _s(p.get("title") or p.get("caption"))
    if title:
        parts.append(f"**Grafico: {title}**")
    for key, label in (
        ("x_axis", "Asse X"),
        ("y_axis", "Asse Y"),
        ("takeaway", "Punto chiave"),
    ):
        val = _s(p.get(key))
        if val:
            parts.append(f"* **{label}:** {val}")
    if rec.raw_content.strip():
        parts.append(rec.raw_content.strip())

    embedded: bool | None = None
    if _s(p.get("asset_path")):
        img_md, ok = _render_image_ref(rec, ws, md_dir)
        parts.append(img_md)
        embedded = ok
    else:
        page = rec.page_refs[0]
        parts.append(f"> **[IMAGE NEEDED - Page {page}: {title or 'Grafico'}]**")
        embedded = False
    return "\n\n".join(parts), embedded


def _audit_markdown(
    md_text: str,
    md_dir: Path,
    included_records: list[ContentRecord],
) -> tuple[bool, list[str], dict[str, Any]]:
    issues: list[str] = []
    md_norm = _norm(md_text)
    md_nums = set(_extract_numbers(md_text))
    lines = md_text.splitlines()

    # 1. Definition term presence
    missing_terms: list[str] = []
    for rec in included_records:
        if rec.content_type == ContentType.DEFINITION:
            term = _s((rec.payload or {}).get("term"))
            if term and _norm(term) not in md_norm:
                missing_terms.append(f"{rec.id}:{term}")
    if missing_terms:
        issues.append(f"Missing definition term(s): {missing_terms}")

    # 2. Numeric token preservation (non-image records)
    missing_nums: list[str] = []
    for rec in included_records:
        if rec.content_type == ContentType.IMAGE_REF:
            continue
        for num in _extract_numbers(rec.raw_content):
            if num not in md_nums:
                missing_nums.append(f"{rec.id}:{num}")
    if missing_nums:
        issues.append(f"Missing numeric token(s): {sorted(set(missing_nums))}")

    # 3. Embedded image links resolve to existing files
    img_links = _IMAGE_LINK_RE.findall(md_text)
    broken_imgs: list[str] = []
    for _alt, target in img_links:
        if target.startswith(("http://", "https://", "file://", "data:")):
            continue
        resolved = (md_dir / target).resolve()
        if not resolved.is_file():
            broken_imgs.append(target)
    if broken_imgs:
        issues.append(f"Broken relative image link(s): {broken_imgs}")

    # 4. Mermaid block syntax checks
    mmd_blocks = _MERMAID_FENCE_RE.findall(md_text)
    for idx, block in enumerate(mmd_blocks, start=1):
        blines = [ln.strip() for ln in block.splitlines() if ln.strip() and not ln.strip().startswith("%%")]
        if not blines or not _MERMAID_HEADER_RE.match(blines[0]):
            issues.append(f"Mermaid block #{idx} missing header line.")
        if "$" in block:
            issues.append(f"Mermaid block #{idx} contains forbidden '$'.")
        for ln in blines:
            if not ln.lower().startswith("subgraph ") and _MERMAID_SPACE_BRACKET_RE.search(ln):
                issues.append(f"Mermaid block #{idx} has space before '[': {ln[:80]}")
                break

    # 5. Blank-line & indentation checks
    for i, ln in enumerate(lines):
        if _IMAGE_NEEDED_RE.match(ln):
            if i > 0 and lines[i - 1].strip() != "":
                issues.append(f"Line {i + 1}: missing blank line before [IMAGE NEEDED] callout.")
            if i + 1 < len(lines) and lines[i + 1].strip() != "":
                issues.append(f"Line {i + 1}: missing blank line after [IMAGE NEEDED] callout.")
        if _TOP_LEVEL_INDENTED_BULLET_RE.match(ln):
            issues.append(f"Line {i + 1}: bullet indented by 4+ spaces.")

    stats = {
        "image_links_count": len(img_links),
        "mermaid_blocks_count": len(mmd_blocks),
        "missing_terms": missing_terms,
        "missing_numbers": sorted(set(missing_nums)),
        "broken_images": broken_imgs,
    }
    return (len(issues) == 0), issues, stats


def synthesize_run(
    ws: Workspace,
    *,
    output_md_path: Path | None = None,
    title: str | None = None,
    pages: list[int] | None = None,
    update_page_status: bool = True,
) -> SynthesizeResult:
    """Build output/final_study_guide.md deterministically from active verified records."""
    md_path = Path(output_md_path).resolve() if output_md_path else (ws.output_dir / "final_study_guide.md").resolve()
    md_path.parent.mkdir(parents=True, exist_ok=True)
    doc_title = _derive_doc_title(ws, explicit_title=title)

    records = ws.query_records(exclude_superseded=True)
    if pages is not None:
        allowed = {int(p) for p in pages}
        records = [r for r in records if any(gp in allowed for gp in r.page_refs)]
    records.sort(key=lambda r: (r.page_refs[0], r.id))

    debug_cache: dict[int, dict[str, Any]] = {}

    def _is_cover_page(gp: int) -> bool:
        if gp not in debug_cache:
            debug_cache[gp] = _load_page_debug(ws, gp)
        return bool(debug_cache[gp].get("is_blank_or_cover"))

    result = SynthesizeResult(md_path=str(md_path), title=doc_title)
    included: list[ContentRecord] = []
    skipped_cover_ids: list[str] = []

    blocks: list[str] = [f"# {doc_title}"]
    current_section_norm = ""
    current_page: int | None = None

    for rec in records:
        gp = rec.page_refs[0]
        if _is_cover_page(gp):
            skipped_cover_ids.append(rec.id)
            result.records_skipped_cover += 1
            continue

        slide_title = _s((rec.payload or {}).get("slide_title"))
        section_label = slide_title or f"Pagina {gp}"
        section_norm = _norm(section_label)

        if section_norm != current_section_norm:
            blocks.append(f"## {section_label}")
            blocks.append(f"*(Pagina {gp})*")
            current_section_norm = section_norm
            current_page = gp
        elif current_page != gp:
            blocks.append(f"*(Pagina {gp})*")
            current_page = gp

        ct = rec.content_type
        rendered = ""
        if ct == ContentType.TEXT:
            rendered = _render_text(rec)
        elif ct == ContentType.DEFINITION:
            rendered = _render_definition(rec)
        elif ct == ContentType.DIAGRAM:
            rendered, has_mmd = _render_diagram(rec, section_label)
            if has_mmd:
                result.diagrams_rendered += 1
        elif ct == ContentType.TABLE:
            rendered = _render_table(rec)
        elif ct == ContentType.FORMULA:
            rendered = _render_formula(rec)
        elif ct == ContentType.EXERCISE:
            rendered = _render_exercise(rec)
        elif ct == ContentType.GRAPH:
            rendered, emb = _render_graph(rec, ws, md_path.parent)
            if emb is True:
                result.images_embedded += 1
            elif emb is False:
                result.images_needed_fallback += 1
        elif ct == ContentType.IMAGE_REF:
            rendered, ok = _render_image_ref(rec, ws, md_path.parent)
            if ok:
                result.images_embedded += 1
            else:
                result.images_needed_fallback += 1
        else:
            rendered = rec.raw_content.strip()

        if rendered:
            # Merge adjacent definition bullets cleanly into one list block
            if (
                ct == ContentType.DEFINITION
                and blocks
                and blocks[-1].startswith("* **")
            ):
                blocks[-1] = blocks[-1] + "\n" + rendered
            else:
                blocks.append(rendered)
            included.append(rec)
            result.records_included += 1

    md_text = "\n\n".join(blocks).rstrip() + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=f".{md_path.name}.", suffix=".tmp", dir=str(md_path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(md_text)
        os.replace(tmp_path, md_path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    audit_ok, audit_issues, audit_stats = _audit_markdown(md_text, md_path.parent, included)
    result.audit_ok = audit_ok
    result.audit_issues = audit_issues

    if update_page_status:
        included_pages = {gp for r in included for gp in r.page_refs}
        for gp in sorted(included_pages):
            pr = ws.get_page(gp)
            if pr is not None and pr.status in _SYNTHESIZABLE_PAGE_STATUSES:
                pr.status = PageStatus.SYNTHESIZED
                ws.upsert_page(pr)
                result.pages_synthesized += 1

    report_payload = {
        "summary": {
            "md_path": result.md_path,
            "title": result.title,
            "records_included": result.records_included,
            "records_skipped_cover": result.records_skipped_cover,
            "images_embedded": result.images_embedded,
            "images_needed_fallback": result.images_needed_fallback,
            "diagrams_rendered": result.diagrams_rendered,
            "pages_synthesized": result.pages_synthesized,
            "audit_ok": result.audit_ok,
            "audit_issues": result.audit_issues,
        },
        "included_record_ids": [r.id for r in included],
        "skipped_cover_record_ids": skipped_cover_ids,
        "audit": audit_stats,
    }
    report_path = ws.write_debug_json("synthesis_report", report_payload)
    result.report_path = ws.to_relpath(report_path)
    return result


def _rewrite_relative_images_to_file_uris(md_text: str, base_dir: Path) -> str:
    def _repl(m: re.Match[str]) -> str:
        alt, target = m.group(1), m.group(2).strip()
        if target.startswith(("http://", "https://", "file://", "data:")):
            return m.group(0)
        resolved = (base_dir / target).resolve()
        if not resolved.is_file():
            return m.group(0)
        return f"![{alt}]({resolved.as_uri()})"

    return _IMAGE_LINK_RE.sub(_repl, md_text)


def export_study_guide_pdf(
    ws: Workspace,
    *,
    md_path: Path | None = None,
    output_pdf_path: Path | None = None,
    title: str | None = None,
    paper_size: str = "A4",
    offline_assets_dir: Path | None = None,
    keep_html: bool = False,
    lang: str = "it",
    progress_callback: Callable[[str], None] | None = None,
) -> PdfExportResult:
    """Export the synthesized Markdown study guide to PDF via convert_mdpdf."""
    import convert_mdpdf  # type: ignore[import-not-found]

    src_md = Path(md_path).resolve() if md_path else (ws.output_dir / "final_study_guide.md").resolve()
    if not src_md.is_file():
        raise FileNotFoundError(f"Synthesized Markdown not found: {src_md}")

    dst_pdf = Path(output_pdf_path).resolve() if output_pdf_path else src_md.with_suffix(".pdf")
    doc_title = _derive_doc_title(ws, explicit_title=title)

    messages: list[str] = []
    mermaid_warnings = 0

    def _on_progress(msg: str) -> None:
        nonlocal mermaid_warnings
        messages.append(msg)
        m = re.search(r"(\d+)\s+Mermaid warning box", msg)
        if m:
            mermaid_warnings = int(m.group(1))
        if progress_callback is not None:
            progress_callback(msg)

    render_md = src_md
    temp_md: Path | None = None
    if dst_pdf.parent != src_md.parent:
        rewritten = _rewrite_relative_images_to_file_uris(
            src_md.read_text(encoding="utf-8"),
            src_md.parent,
        )
        fd, tmp_name = tempfile.mkstemp(prefix="synth_pdf_", suffix=".md")
        temp_md = Path(tmp_name)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(rewritten)
        render_md = temp_md

    try:
        out_path = convert_mdpdf.convert_md_to_pdf(
            render_md,
            dst_pdf,
            progress_callback=_on_progress,
            title=doc_title,
            paper_size=paper_size,
            offline_assets_dir=offline_assets_dir,
            keep_html=keep_html,
            lang=lang,
        )
    finally:
        if temp_md is not None:
            temp_md.unlink(missing_ok=True)

    return PdfExportResult(
        md_path=str(src_md),
        pdf_path=str(out_path),
        title=doc_title,
        size_bytes=out_path.stat().st_size if out_path.is_file() else 0,
        mermaid_warnings=mermaid_warnings,
        messages=messages,
    )
