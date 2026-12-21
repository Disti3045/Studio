from __future__ import annotations

import argparse
import html
import re
import sys
import urllib.request
from pathlib import Path
from typing import Callable

import markdown

try:
    from pygments import highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import TextLexer, get_lexer_by_name
    from pygments.util import ClassNotFound
    _HAS_PYGMENTS = True
except ImportError:
    _HAS_PYGMENTS = False

# Pinned CDN assets (used when local assets/ cache is not present)
MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@12/dist/mermaid.min.js"
KATEX_VERSION = "0.19.1"
KATEX_BASE_CDN = f"https://cdn.jsdelivr.net/npm/katex@{KATEX_VERSION}/dist"

ProgressCallback = Callable[[str], None]

# Regex patterns for pre-Markdown extraction
_CHUNK_COMMENT_RE = re.compile(r"^[ \t]*<!--\s*Pages\s+([^>]+?)\s*-->[ \t]*$", re.MULTILINE)
_FENCE_RE = re.compile(
    r"^(?P<indent>[ \t]{0,3})(?P<fence>`{3,}|~{3,})[ \t]*(?P<info>[^\n]*)\n"
    r"(?P<body>.*?)"
    r"^[ \t]{0,3}(?P=fence)[ \t]*$",
    re.MULTILINE | re.DOTALL,
)
_INLINE_CODE_RE = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1", re.DOTALL)
_DISPLAY_DOLLAR_RE = re.compile(r"(?<!\\)\$\$(.+?)(?<!\\)\$\$", re.DOTALL)
_DISPLAY_BRACKET_RE = re.compile(r"(?<!\\)\\\[(.+?)(?<!\\)\\\]", re.DOTALL)
_INLINE_PAREN_RE = re.compile(r"(?<!\\)\\\((.+?)(?<!\\)\\\)", re.DOTALL)
_INLINE_DOLLAR_RE = re.compile(
    r"(?<!\\)\$(?!\s)((?:\\\$|[^$\n])+?)(?<!\s)(?<!\\)\$(?!\d)"
)
# Matches US/EU currency numbers & simple ranges (e.g., 100.000, 106,957 to 139,529, 500k)
_CURRENCY_LIKE_RE = re.compile(
    r"^\d[\d,.\s]*(?:k|m|b)?(?:\s*(?:[-–—/]|to|and|or|a|e)\s*\$?\d[\d,.\s]*(?:k|m|b)?)?$",
    re.IGNORECASE,
)

# Robust IMAGE NEEDED matcher: matches quoted (> **...**), bare, unbolded, or missing trailing ]
_IMAGE_NEEDED_LINE_RE = re.compile(
    r"^[ \t]*(?:>\s*)?(?:\*\*)?\[\s*IMAGE\s+NEEDED\s*[—–\-:]\s*(.*?)\s*(?:\](?:\*\*)?|\*\*)?[ \t]*$",
    re.IGNORECASE,
)
_IMAGE_NEEDED_INLINE_SPLIT_RE = re.compile(
    r"(\](?:\*\*)?\s*)(?=(?:\*\*)?\[\s*IMAGE\s+NEEDED\s*[—–\-:])",
    re.IGNORECASE,
)

# ASCII box detector (+----+----+)
_ASCII_BORDER_RE = re.compile(r"^[ \t]*\+[-=+:]+\+[ \t]*$")
_ASCII_ROW_RE = re.compile(r"^[ \t]*\|.*\|[ \t]*$")

# Table & list normalization helpers
_TABLE_SEP_RE = re.compile(r"^[ \t]*\|?[:\-]{2,}(?:\s*\|\s*[:\-]{2,})+\|?[ \t]*$")
_LIST_ITEM_RE = re.compile(r"^(?P<indent>[ \t]*)(?P<marker>[*+\-]|\d+\.)[ \t]{1,}(?P<rest>.*)$")

# Mermaid sanitizer patterns
_MMD_NODE_SPACE_RE = re.compile(r"(\b[A-Za-z_][A-Za-z0-9_]*)[ \t]+(\[|\(\(|\(|\{\{|\{)")
_MMD_SUBGRAPH_RE = re.compile(r"^([ \t]*subgraph[ \t]+)(.+?)[ \t]*$", re.MULTILINE | re.IGNORECASE)
_MMD_BRACKET_LABEL_RE = re.compile(
    r"(\b[A-Za-z_][A-Za-z0-9_]*)\[(?!\")([^\]]+)\]"
)


def _default_assets_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "assets"
    return Path(__file__).resolve().parent / "assets"


def download_offline_assets(
    assets_dir: str | Path | None = None,
    progress_callback: ProgressCallback | None = None,
) -> Path:
    """Download Mermaid v12 + KaTeX 0.19.1 (+ woff2 fonts) locally for offline PDF builds."""
    root = Path(assets_dir) if assets_dir else _default_assets_dir()
    mermaid_dir = root / "mermaid"
    katex_dir = root / "katex"
    fonts_dir = katex_dir / "fonts"
    mermaid_dir.mkdir(parents=True, exist_ok=True)
    fonts_dir.mkdir(parents=True, exist_ok=True)

    def _fetch(url: str, dest: Path) -> None:
        if progress_callback:
            progress_callback(f"Downloading {dest.name}...")
        req = urllib.request.Request(url, headers={"User-Agent": "StudyGuideStudio/1.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            dest.write_bytes(resp.read())

    _fetch(MERMAID_CDN, mermaid_dir / "mermaid.min.js")
    _fetch(f"{KATEX_BASE_CDN}/katex.min.css", katex_dir / "katex.min.css")
    _fetch(f"{KATEX_BASE_CDN}/katex.min.js", katex_dir / "katex.min.js")
    _fetch(f"{KATEX_BASE_CDN}/contrib/auto-render.min.js", katex_dir / "auto-render.min.js")

    css_text = (katex_dir / "katex.min.css").read_text(encoding="utf-8")
    font_files = sorted(set(re.findall(r"fonts/(KaTeX_[A-Za-z0-9_-]+\.woff2)", css_text)))
    for fname in font_files:
        dest = fonts_dir / fname
        if not dest.is_file():
            _fetch(f"{KATEX_BASE_CDN}/fonts/{fname}", dest)

    if progress_callback:
        progress_callback(f"Cached offline assets in {root}")
    return root


def _sanitize_mermaid_label(raw: str) -> str:
    """Make a Mermaid label safe inside double quotes."""
    s = raw.strip()
    # Normalize <br> variants to <br/>
    s = re.sub(r"<br\s*/?>", "<br/>", s, flags=re.IGNORECASE)
    # Remove bold/italic HTML tags that can trip strict parsers inside unquoted text
    s = re.sub(r"</?(?:b|i|em|strong|span)\b[^>]*>", "", s, flags=re.IGNORECASE)
    # Escape internal double quotes
    s = s.replace('"', "&quot;")
    # Avoid bare LaTeX delimiters inside Mermaid labels
    s = s.replace("$$", "")
    return s


def sanitize_mermaid_source(source: str) -> str:
    """
    Auto-repair common LLM-generated Mermaid syntax errors:
      1. Space between node ID and opening bracket (`B [Mercato]` -> `B[Mercato]`)
      2. Unquoted subgraph titles containing spaces/punctuation
      3. Unquoted `[...]` node labels containing (), :, ', <br>, $, etc.
    """
    text = source.replace("\r\n", "\n").replace("\r", "\n")

    # 1. Remove spaces ONLY between a node ID and opening '[' (outside existing [...])
    def _fix_node_space_line(line: str) -> str:
        # Never touch subgraph lines here
        if re.match(r"^[ \t]*subgraph\b", line, re.IGNORECASE):
            return line
        # Fix `ID [label]` at start of line or after link/separator
        return re.sub(
            r"(^|[\s;|&>])([A-Za-z_][A-Za-z0-9_]*)[ \t]+(\[)",
            r"\1\2\3",
            line,
        )

    text = "\n".join(_fix_node_space_line(ln) for ln in text.split("\n"))

    # 2. Quote unquoted subgraph titles with spaces or special characters
    sg_counter = 0

    def _fix_subgraph(m: re.Match[str]) -> str:
        nonlocal sg_counter
        prefix, rest = m.group(1), m.group(2).strip()
        # Already has explicit ID + quoted bracket title: subgraph S1 ["Title"]
        if re.match(r'^[A-Za-z_][A-Za-z0-9_]*\s*\[\s*".*"\s*\]$', rest):
            return m.group(0)
        # Already quoted: subgraph "Title"
        if rest.startswith('"') and rest.endswith('"'):
            return m.group(0)
        # Explicit ID with unquoted bracket title: subgraph S1 [Title]
        m_id_brk = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*\[([^\]]+)\]$', rest)
        if m_id_brk:
            sg_id, title = m_id_brk.group(1), _sanitize_mermaid_label(m_id_brk.group(2))
            return f'{prefix}{sg_id} ["{title}"]'
        # Single clean identifier: subgraph Inputs
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", rest):
            return m.group(0)
        # Free-text title containing spaces, colons, parens, slashes, etc.
        sg_counter += 1
        title = _sanitize_mermaid_label(rest)
        return f'{prefix}SG{sg_counter} ["{title}"]'

    text = _MMD_SUBGRAPH_RE.sub(_fix_subgraph, text)

    # 3. Wrap unquoted rectangular node labels ID[...] in double quotes
    def _fix_rect_node(m: re.Match[str]) -> str:
        node_id, label = m.group(1), m.group(2)
        if node_id.lower() in {"subgraph", "click", "style"}:
            return m.group(0)
        cleaned = _sanitize_mermaid_label(label)
        return f'{node_id}["{cleaned}"]'

    text = _MMD_BRACKET_LABEL_RE.sub(_fix_rect_node, text)

    # 4. Fix nested unescaped brackets/quotes inside already-quoted node labels
    _mmd_edge_alt = (
        r"<-\.->|<-->|<==>|\-\.->|-->|==>|\-\.-|---|===|~~~|o--o|x--x|--[ox]"
        r"|--\s|-\.\s|==\s"
    )
    _mmd_inner_edge_re = re.compile(rf'"\]\s*(?:{_mmd_edge_alt})')
    _mmd_quoted_node_re = re.compile(
        rf'(\b[A-Za-z_][A-Za-z0-9_]*)\["([^\n]+?)"\](?=\s*(?:$|{_mmd_edge_alt}|;|[|&]))',
        flags=re.MULTILINE,
    )

    def _fix_nested_quotes(m: re.Match[str]) -> str:
        node_id, inner = m.group(1), m.group(2)
        if node_id.lower() in {"subgraph", "click", "style"}:
            return m.group(0)
        if _mmd_inner_edge_re.search(inner):
            return m.group(0)
        cleaned = inner.replace('["', '(').replace('"]', ')').replace('"', "'")
        return f'{node_id}["{_sanitize_mermaid_label(cleaned)}"]'

    text = _mmd_quoted_node_re.sub(_fix_nested_quotes, text)

    return text

def _normalize_markdown_layout(md_text: str) -> str:
    """
    Normalize common LLM Markdown quirks BEFORE parsing:
      - Split merged [IMAGE NEEDED] callouts onto separate lines
      - Insert blank lines before/after lists, pipe tables, and blockquotes
      - Collapse excessive spaces after list markers (`*   ` -> `* `)
      - Trim accidental 4+ space indent on top-level bullet items
      - Wrap bare ASCII box diagrams (+---+ / |...|) in a fenced `ascii-box` block
    """
    raw = md_text.replace("\r\n", "\n").replace("\r", "\n")

    # Split multiple [IMAGE NEEDED] callouts glued on one line
    raw = _IMAGE_NEEDED_INLINE_SPLIT_RE.sub(r"\1\n\n", raw)

    lines = raw.split("\n")
    out: list[str] = []
    in_fence = False
    fence_marker = ""
    list_base_indent = 0
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # Track fenced code blocks verbatim
        m_fence = re.match(r"^[ \t]{0,3}(`{3,}|~{3,})", line)
        if m_fence:
            marker = m_fence.group(1)
            if not in_fence:
                in_fence = True
                fence_marker = marker[0] * len(marker)
            elif marker[0] == fence_marker[0] and len(marker) >= len(fence_marker):
                in_fence = False
                fence_marker = ""
            out.append(line)
            i += 1
            continue

        if in_fence:
            out.append(line)
            i += 1
            continue

        # Detect bare ASCII box blocks (+---+ ... | ... | ... +---+)
        if _ASCII_BORDER_RE.match(line):
            j = i + 1
            while j < n and (_ASCII_BORDER_RE.match(lines[j]) or _ASCII_ROW_RE.match(lines[j])):
                j += 1
            if j - i >= 3:
                if out and out[-1].strip() != "":
                    out.append("")
                out.append("```ascii-box")
                out.extend(lines[i:j])
                out.append("```")
                out.append("")
                i = j
                continue

        # Ensure blank line before Markdown pipe tables
        if (
            "|" in line
            and i + 1 < n
            and _TABLE_SEP_RE.match(lines[i + 1])
            and out
            and out[-1].strip() != ""
        ):
            out.append("")

        # Normalize list items (`*   ` -> `* `, strip accidental 4-space base indent)
        m_list = _LIST_ITEM_RE.match(line)
        if m_list:
            raw_indent = len(m_list.group("indent").replace("\t", "  "))
            marker = m_list.group("marker")
            rest = m_list.group("rest")
            prev = out[-1] if out else ""
            prev_is_list = bool(_LIST_ITEM_RE.match(prev)) if prev else False
            prev_is_blank = (prev.strip() == "")
            if not prev_is_blank and not prev_is_list:
                out.append("")
                list_base_indent = raw_indent if raw_indent >= 4 else 0
            adj_indent = max(0, raw_indent - list_base_indent)
            out.append(f"{' ' * adj_indent}{marker} {rest}")
            i += 1
            continue
        elif stripped != "":
            list_base_indent = 0

        # Ensure blank line before standalone blockquotes
        if stripped.startswith(">") and out and out[-1].strip() != "" and not out[-1].lstrip().startswith(">"):
            out.append("")

        out.append(line)
        i += 1

    return "\n".join(out)


def _render_code_block(code: str, lang: str) -> str:
    clean_lang = (lang.strip().split()[0].lower() if lang.strip() else "")
    if clean_lang == "ascii-box":
        escaped = html.escape(code)
        return f'<div class="diagram-box"><pre>{escaped}</pre></div>'

    badge = (
        f'<span class="code-lang">{html.escape(clean_lang)}</span>'
        if clean_lang
        else ""
    )
    if _HAS_PYGMENTS:
        try:
            lexer = get_lexer_by_name(clean_lang, stripall=False) if clean_lang else TextLexer()
        except ClassNotFound:
            lexer = TextLexer()
        formatter = HtmlFormatter(cssclass="codehilite", nowrap=False)
        highlighted = highlight(code, lexer, formatter)
        return f'<div class="code-card">{badge}{highlighted}</div>'

    escaped = html.escape(code)
    return (
        f'<div class="code-card">{badge}'
        f'<pre class="code-fallback"><code>{escaped}</code></pre></div>'
    )


def _preprocess_and_render_markdown(
    md_text: str,
) -> tuple[str, bool, bool, str]:
    """
    Convert Markdown to HTML while protecting Mermaid diagrams, figure cards,
    code blocks, inline code, and LaTeX math from parser corruption.
    Returns (html_body, has_mermaid, has_math, pygments_css).
    """
    placeholders: dict[str, str] = {}
    has_mermaid = False
    has_math = False
    counter = 0

    def _stash(raw_html: str, *, block: bool = False) -> str:
        nonlocal counter
        counter += 1
        token = f"SGXBLK{counter}XEND" if block else f"SGXINL{counter}XEND"
        placeholders[token] = raw_html
        return f"\n\n{token}\n\n" if block else token

    # 0. Normalize spacing, merged IMAGE NEEDED lines, ASCII boxes, tables, and lists
    text = _normalize_markdown_layout(md_text)

    # 1. Upgrade chunk markers (<!-- Pages X–Y -->) into subtle page-range dividers
    def _replace_chunk_comment(m: re.Match[str]) -> str:
        label = html.escape(m.group(1).strip())
        return _stash(
            f'<div class="chunk-marker"><span>Source Pages {label}</span></div>',
            block=True,
        )

    text = _CHUNK_COMMENT_RE.sub(_replace_chunk_comment, text)

    # 2. Extract fenced code blocks (Mermaid sanitized + highlighted code + ascii-box)
    def _replace_fence(m: re.Match[str]) -> str:
        nonlocal has_mermaid
        info = m.group("info").strip()
        lang = info.split()[0].lower() if info else ""
        body = m.group("body").rstrip("\n")
        if lang == "mermaid":
            has_mermaid = True
            sanitized = sanitize_mermaid_source(body)
            escaped = html.escape(sanitized)
            return _stash(
                '<figure class="mermaid-card">'
                f'<pre class="mermaid-source">{escaped}</pre>'
                "</figure>",
                block=True,
            )
        return _stash(_render_code_block(body, info), block=True)

    text = _FENCE_RE.sub(_replace_fence, text)

    # 3. Extract [IMAGE NEEDED - ...] callouts BEFORE Markdown parsing so they never merge
    img_lines: list[str] = []
    for line in text.split("\n"):
        m_img = _IMAGE_NEEDED_LINE_RE.match(line)
        if m_img:
            desc = html.escape(m_img.group(1).strip().rstrip("]").strip())
            if desc:
                img_lines.append(
                    _stash(
                        '<div class="image-needed-card">'
                        '<div class="image-needed-tag">FIGURE REFERENCE</div>'
                        f'<div class="image-needed-body">{desc}</div>'
                        "</div>",
                        block=True,
                    )
                )
                continue
        img_lines.append(line)
    text = "\n".join(img_lines)

    # 4. Extract inline code spans so $VAR inside code is never parsed as math
    def _replace_inline_code(m: re.Match[str]) -> str:
        return _stash(f"<code>{html.escape(m.group(2))}</code>", block=False)

    text = _INLINE_CODE_RE.sub(_replace_inline_code, text)

    # 5. Extract display math blocks ($$...$$ and \[...\])
    def _replace_display_math(m: re.Match[str]) -> str:
        nonlocal has_math
        has_math = True
        expr = html.escape(m.group(1).strip())
        return _stash(
            f'<div class="math-display-wrap">$${expr}$$</div>',
            block=True,
        )

    text = _DISPLAY_DOLLAR_RE.sub(_replace_display_math, text)
    text = _DISPLAY_BRACKET_RE.sub(_replace_display_math, text)

    # 6. Extract inline math (\(...\) and currency-safe $...$)
    def _replace_inline_paren(m: re.Match[str]) -> str:
        nonlocal has_math
        has_math = True
        expr = html.escape(m.group(1).strip())
        return _stash(f'<span class="math-inline">\\({expr}\\)</span>', block=False)

    def _replace_inline_dollar(m: re.Match[str]) -> str:
        nonlocal has_math
        raw_inner = m.group(1).strip()
        if _CURRENCY_LIKE_RE.match(raw_inner):
            return m.group(0)
        has_math = True
        expr = html.escape(raw_inner)
        return _stash(f'<span class="math-inline">\\({expr}\\)</span>', block=False)

    text = _INLINE_PAREN_RE.sub(_replace_inline_paren, text)
    text = _INLINE_DOLLAR_RE.sub(_replace_inline_dollar, text)

    # 7. Render remaining Markdown (tables, TOC-friendly IDs, lists, definitions, etc.)
    rendered = markdown.markdown(
        text,
        extensions=["tables", "toc", "sane_lists", "def_list", "admonition", "smarty"],
        extension_configs={
            "toc": {"permalink": False},
        },
        output_format="html5",
    )

    # 8. Restore placeholders cleanly (unwrap <p> around block elements for valid HTML5)
    for token, snippet in placeholders.items():
        if token.startswith("SGXBLK"):
            rendered = re.sub(
                rf"<p>\s*{re.escape(token)}\s*</p>",
                lambda _m, s=snippet: s,
                rendered,
            )
            rendered = rendered.replace(token, snippet)
        else:
            rendered = rendered.replace(token, snippet)

    pygments_css = (
        HtmlFormatter(cssclass="codehilite").get_style_defs(".codehilite")
        if _HAS_PYGMENTS
        else ""
    )
    return rendered, has_mermaid, has_math, pygments_css


def _extract_title(md_text: str, fallback: str) -> str:
    m = re.search(r"^#\s+(.+?)\s*$", md_text, re.MULTILINE)
    return m.group(1).strip() if m else fallback


def _build_css(pygments_css: str, paper_size: str) -> str:
    return f"""
@page {{
  size: {paper_size};
}}

:root {{
  --ink: #0F172A;
  --ink-soft: #334155;
  --muted: #64748B;
  --border: #DCE4EE;
  --border-soft: #E8EEF5;
  --surface: #F8FAFC;
  --accent: #2563EB;
  --accent-dark: #1D4ED8;
  --accent-soft: #EFF6FF;
  --accent-border: #BFDBFE;
  --warn-bg: #FFFBEB;
  --warn-border: #FDE68A;
  --warn-ink: #92400E;
}}

* {{
  box-sizing: border-box;
}}

html, body {{
  margin: 0;
  padding: 0;
  background: #FFFFFF;
  color: var(--ink);
  font-family: "Inter", "Segoe UI", "Ubuntu", "Noto Sans", system-ui, sans-serif;
  font-size: 9.6pt;
  line-height: 1.52;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}}

/* ---- Headings & Orphan Control ---- */
h1, h2, h3, h4, h5, h6 {{
  color: var(--ink);
  font-weight: 700;
  line-height: 1.25;
  break-after: avoid;
  page-break-after: avoid;
  margin-bottom: 0.42em;
}}

h1 {{
  font-size: 20pt;
  letter-spacing: -0.02em;
  margin-top: 0;
  padding-bottom: 10px;
  border-bottom: 2.5px solid var(--accent);
}}

h2 {{
  font-size: 13.5pt;
  margin-top: 1.45em;
  padding: 5px 0 5px 10px;
  border-left: 3.5px solid var(--accent);
  background: linear-gradient(90deg, var(--accent-soft) 0%, transparent 100%);
  border-radius: 0 4px 4px 0;
}}

h3 {{
  font-size: 11pt;
  margin-top: 1.15em;
  color: var(--accent-dark);
}}

h4 {{
  font-size: 9.8pt;
  margin-top: 0.9em;
  color: var(--ink-soft);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}}

/* ---- Paragraphs & Lists ---- */
p {{
  margin: 0 0 0.62em 0;
  orphans: 3;
  widows: 3;
}}

ul, ol {{
  margin: 0.25em 0 0.72em 0;
  padding-left: 1.35em;
}}

li {{
  margin-bottom: 0.24em;
  orphans: 2;
  widows: 2;
}}

li > ul, li > ol {{
  margin-top: 0.2em;
  margin-bottom: 0.25em;
}}

strong {{
  color: var(--ink);
  font-weight: 700;
}}

hr {{
  border: 0;
  border-top: 1px solid var(--border);
  margin: 1.3em 0;
  break-after: avoid;
  page-break-after: avoid;
}}

/* ---- Chunk Range Marker ---- */
.chunk-marker {{
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 1.15em 0 0.55em 0;
  break-after: avoid;
  page-break-after: avoid;
}}

.chunk-marker::before,
.chunk-marker::after {{
  content: "";
  flex: 1;
  height: 1px;
  background: var(--border);
}}

.chunk-marker span {{
  font-size: 7.5pt;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--accent-dark);
  background: var(--accent-soft);
  border: 1px solid var(--accent-border);
  border-radius: 999px;
  padding: 2px 9px;
}}

/* ---- Tables (Print-safe borders, repeating header, no split rows) ---- */
table {{
  width: 100%;
  table-layout: auto;
  border-collapse: separate;
  border-spacing: 0;
  margin: 0.8em 0 1.0em 0;
  font-size: 8.7pt;
  border: 1px solid var(--border);
  border-radius: 6px;
}}

table.table-keep-together {{
  break-inside: avoid;
  page-break-inside: avoid;
}}

thead {{
  display: table-header-group;
}}

tr {{
  break-inside: avoid;
  page-break-inside: avoid;
}}

th {{
  background: #F1F5F9;
  color: var(--ink);
  font-weight: 700;
  text-align: left;
  padding: 6px 9px;
  border-bottom: 1.5px solid var(--border);
  border-right: 1px solid var(--border-soft);
  overflow-wrap: anywhere;
  word-break: normal;
}}

td {{
  padding: 5.5px 9px;
  vertical-align: top;
  border-bottom: 1px solid var(--border-soft);
  border-right: 1px solid var(--border-soft);
  overflow-wrap: anywhere;
  word-break: normal;
}}

th:last-child, td:last-child {{
  border-right: none;
}}

thead tr:first-child th:first-child {{
  border-top-left-radius: 5px;
}}

thead tr:first-child th:last-child {{
  border-top-right-radius: 5px;
}}

tbody tr:nth-child(even) {{
  background: var(--surface);
}}

tbody tr:last-child td {{
  border-bottom: none;
}}

tbody tr:last-child td:first-child {{
  border-bottom-left-radius: 5px;
}}

tbody tr:last-child td:last-child {{
  border-bottom-right-radius: 5px;
}}

/* ---- Blockquotes & Image-Needed Cards ---- */
blockquote {{
  margin: 0.7em 0;
  padding: 8px 13px;
  background: var(--surface);
  border-left: 3px solid var(--accent);
  border-radius: 0 6px 6px 0;
  color: var(--ink-soft);
  break-inside: avoid;
  page-break-inside: avoid;
}}

blockquote p:last-child {{
  margin-bottom: 0;
}}

.image-needed-card {{
  margin: 0.75em 0;
  padding: 9px 13px;
  background: var(--warn-bg);
  border: 1.2px dashed #F59E0B;
  border-radius: 8px;
  break-inside: avoid;
  page-break-inside: avoid;
}}

.image-needed-tag {{
  font-size: 7pt;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: var(--warn-ink);
  margin-bottom: 2px;
}}

.image-needed-body {{
  font-size: 8.8pt;
  color: #78350F;
}}

/* ---- ASCII Diagram Boxes ---- */
.diagram-box {{
  margin: 0.8em 0;
  padding: 10px 14px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  text-align: center;
  break-inside: avoid;
  page-break-inside: avoid;
}}

.diagram-box pre {{
  display: inline-block;
  margin: 0;
  text-align: left;
  font-family: "JetBrains Mono", "Cascadia Code", "Consolas", monospace;
  font-size: 8.2pt;
  line-height: 1.35;
  white-space: pre;
  color: var(--ink);
}}

/* ---- Code Blocks & Inline Code ---- */
code {{
  font-family: "JetBrains Mono", "Cascadia Code", "Consolas", monospace;
  font-size: 8.4pt;
  background: #F1F5F9;
  color: #0F172A;
  padding: 1px 4px;
  border-radius: 4px;
  border: 1px solid #E2E8F0;
}}

.code-card {{
  position: relative;
  margin: 0.75em 0 0.9em 0;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  overflow: hidden;
  break-inside: avoid;
  page-break-inside: avoid;
}}

.code-lang {{
  display: block;
  font-family: "Inter", "Segoe UI", sans-serif;
  font-size: 7pt;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--muted);
  background: #F1F5F9;
  border-bottom: 1px solid var(--border);
  padding: 3px 10px;
}}

.code-card pre,
.codehilite pre {{
  margin: 0;
  padding: 9px 12px;
  font-family: "JetBrains Mono", "Cascadia Code", "Consolas", monospace;
  font-size: 8pt;
  line-height: 1.44;
  white-space: pre-wrap;
  word-break: break-word;
  background: transparent;
}}

.code-card code {{
  background: transparent;
  border: none;
  padding: 0;
  font-size: inherit;
}}

/* ---- Mermaid Diagram Cards (Centered labels, proportional sizing) ---- */
.mermaid-card {{
  margin: 0.7em auto 0.85em auto;
  padding: 10px 12px;
  background: #FFFFFF;
  border: 1px solid var(--border);
  border-radius: 10px;
  text-align: center;
  overflow: hidden;
  break-inside: avoid;
  page-break-inside: avoid;
}}

.mermaid-card svg {{
  display: block;
  margin: 0 auto;
  max-width: 100% !important;
  max-height: 125mm !important;
  width: auto !important;
  height: auto !important;
}}

.mermaid-card foreignObject {{
  overflow: visible !important;
}}

.mermaid-card .nodeLabel,
.mermaid-card .edgeLabel {{
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  line-height: 1.25;
  padding: 1px 4px;
  font-family: "Inter", "Segoe UI", "Ubuntu", "Noto Sans", sans-serif;
}}

.mermaid-error {{
  text-align: left;
  background: var(--warn-bg);
  border: 1px solid var(--warn-border);
  border-radius: 6px;
  padding: 8px 10px;
  font-size: 7.8pt;
  color: var(--warn-ink);
}}

.mermaid-error pre {{
  margin: 6px 0 0 0;
  white-space: pre-wrap;
  word-break: break-word;
  color: #451A03;
  font-family: "JetBrains Mono", "Consolas", monospace;
}}

/* ---- Math (KaTeX) ---- */
img {{
  display: block;
  max-width: 100%;
  max-height: 90mm;
  width: auto;
  height: auto;
  margin: 0 auto;
  border-radius: 6px;
  border: 1px solid #E2E8F0;
  break-inside: avoid;
  page-break-inside: avoid;
}}

/* Single standalone image */
figure.fig-single {{
  margin: 0.7em auto 0.85em auto;
  text-align: center;
  break-inside: avoid;
  page-break-inside: avoid;
}}

figure.fig-single img {{
  max-width: 92%;
  max-height: 95mm;
  object-fit: contain;
}}

/* 2+ consecutive images grouped into one horizontal row */
.fig-row {{
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  column-gap: 3mm;
  align-items: stretch;
  width: 100%;
  margin: 0.7em 0 0.85em 0;
  break-inside: avoid;
  page-break-inside: avoid;
}}

.fig-row.fig-count-2 {{
  grid-template-columns: repeat(2, minmax(0, 1fr));
}}

.fig-row.fig-count-4 {{
  grid-template-columns: repeat(4, minmax(0, 1fr));
}}

.fig-row .fig-cell {{
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 0;
  margin: 0;
  padding: 0;
}}

.fig-row .fig-cell img {{
  max-width: 100%;
  max-height: 58mm;
  width: auto;
  height: auto;
  margin: auto 0;
  object-fit: contain;
}}

.fig-row.fig-count-2 .fig-cell img {{
  max-height: 68mm;
}}

.fig-row.fig-count-3 .fig-cell img {{
  max-height: 58mm;
}}

.fig-row.fig-count-4 .fig-cell img {{
  max-height: 48mm;
}}

figure.fig-single figcaption,
.fig-row .fig-cell figcaption {{
  margin-top: 2mm;
  font-size: 8pt;
  line-height: 1.25;
  color: var(--ink-soft);
  text-align: center;
}}


/* Fallback for ungrouped images (removed break-after: avoid chaining) */
p:has(> img) {{
  text-align: center;
  margin: 0.7em 0 0.25em 0;
  break-inside: avoid;
  page-break-inside: avoid;
}}

p:has(> img) + p:has(> em:only-child) {{
  text-align: center;
  font-size: 8.5pt;
  color: var(--ink-soft);
  margin: 0 0 0.9em 0;
}}

h1 + p:has(> em:only-child),
h2 + p:has(> em:only-child),
h3 + p:has(> em:only-child) {{
  font-size: 8.5pt;
  color: var(--ink-soft);
  margin: -0.15em 0 0.65em 0;
  break-after: avoid;
  page-break-after: avoid;
}}

.math-display-wrap {{
  margin: 0.7em 0;
  padding: 6px 10px;
  overflow-x: hidden;
  text-align: center;
  break-inside: avoid;
  page-break-inside: avoid;
}}

.katex-display {{
  margin: 0.25em 0 !important;
}}

/* ---- Pygments Syntax Highlighting ---- */
{pygments_css}
"""


def _build_asset_tags(
    has_mermaid: bool, has_math: bool, assets_dir: Path
) -> tuple[str, str, bool]:
    """Return (head_tags, script_tags, all_local) preferring local cached assets over CDN."""
    head_parts: list[str] = []
    script_parts: list[str] = []
    all_local = True

    if has_math:
        local_katex = assets_dir / "katex"
        if (local_katex / "katex.min.css").is_file() and (local_katex / "katex.min.js").is_file():
            head_parts.append(f'<link rel="stylesheet" href="{(local_katex / "katex.min.css").as_uri()}">')
            script_parts.append(f'<script src="{(local_katex / "katex.min.js").as_uri()}"></script>')
            script_parts.append(f'<script src="{(local_katex / "auto-render.min.js").as_uri()}"></script>')
        else:
            all_local = False
            head_parts.append(f'<link rel="stylesheet" href="{KATEX_BASE_CDN}/katex.min.css">')
            script_parts.append(f'<script src="{KATEX_BASE_CDN}/katex.min.js"></script>')
            script_parts.append(f'<script src="{KATEX_BASE_CDN}/contrib/auto-render.min.js"></script>')

    if has_mermaid:
        local_mmd = assets_dir / "mermaid" / "mermaid.min.js"
        if local_mmd.is_file():
            script_parts.append(f'<script src="{local_mmd.as_uri()}"></script>')
        else:
            all_local = False
            script_parts.append(f'<script src="{MERMAID_CDN}"></script>')

    return "\n".join(head_parts), "\n".join(script_parts), all_local


def _build_html_document(
    body_html: str,
    title: str,
    has_mermaid: bool,
    has_math: bool,
    pygments_css: str,
    paper_size: str,
    assets_dir: Path,
    lang: str = "it",
) -> tuple[str, bool]:
    head_assets, script_assets, all_local = _build_asset_tags(has_mermaid, has_math, assets_dir)
    css = _build_css(pygments_css, paper_size)

    html_doc = f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
  <meta charset="utf-8">
  <title>{html.escape(title)}</title>
  {head_assets}
  <style>{css}</style>
</head>
<body>
  <main class="study-doc">
    {body_html}
  </main>
  {script_assets}
  <script>
    window.__STUDY_GUIDE_READY = false;
    window.__MERMAID_ERRORS = 0;

    async function renderStudyGuideAssets() {{
      try {{
        if (document.fonts && document.fonts.ready) {{
          await document.fonts.ready;
        }}

        // 0. Keep compact tables (<= 6 rows) together on a single page
        document.querySelectorAll("table").forEach(tbl => {{
          if (tbl.querySelectorAll("tr").length <= 6) {{
            tbl.classList.add("table-keep-together");
          }}
        }});

        // 0.5. Group consecutive standalone images into horizontal rows (max 3 per row)
        function isIgnorableNode(node) {{
          if (node.nodeType === Node.COMMENT_NODE) return true;
          if (node.nodeType === Node.TEXT_NODE) return node.textContent.trim() === "";
          return node.nodeType === Node.ELEMENT_NODE && node.tagName === "BR";
        }}

        function isCaptionOnlyP(el) {{
          if (!el || el.tagName !== "P") return false;
          let foundEm = false;
          for (const node of el.childNodes) {{
            if (isIgnorableNode(node)) continue;
            if (node.nodeType === Node.ELEMENT_NODE && node.tagName === "EM" && !foundEm) {{
              foundEm = true;
              continue;
            }}
            return false;
          }}
          return foundEm;
        }}

        function extractImageItems(el) {{
          if (!el || el.nodeType !== Node.ELEMENT_NODE) return null;
          if (el.tagName === "FIGURE" && !el.classList.contains("mermaid-card")) {{
            const imgs = el.querySelectorAll("img");
            if (imgs.length !== 1) return null;
            const cap = el.querySelector("figcaption");
            return [{{ img: imgs[0], captionHtml: cap ? cap.innerHTML : null }}];
          }}
          if (el.tagName !== "P") return null;

          const items = [];
          for (const node of el.childNodes) {{
            if (isIgnorableNode(node)) continue;
            if (node.nodeType === Node.ELEMENT_NODE && node.tagName === "IMG") {{
              items.push({{ img: node, captionHtml: null }});
              continue;
            }}
            if (
              node.nodeType === Node.ELEMENT_NODE &&
              node.tagName === "EM" &&
              items.length > 0 &&
              items[items.length - 1].captionHtml === null
            ) {{
              items[items.length - 1].captionHtml = node.innerHTML;
              continue;
            }}
            // Mixed prose + image; leave untouched
            return null;
          }}
          return items.length > 0 ? items : null;
        }}

        function cleanImgElement(img) {{
          img.removeAttribute("width");
          img.removeAttribute("height");
          img.removeAttribute("style");
          return img;
        }}

        function buildCell(item, cls) {{
          const fig = document.createElement("figure");
          fig.className = cls;
          fig.appendChild(cleanImgElement(item.img));
          if (item.captionHtml !== null && item.captionHtml.trim() !== "") {{
            const cap = document.createElement("figcaption");
            cap.innerHTML = item.captionHtml;
            fig.appendChild(cap);
          }}
          return fig;
        }}

        function splitIntoRows(total, maxPerRow) {{
          if (total <= maxPerRow) return [total];
          const numRows = Math.ceil(total / maxPerRow);
          const base = Math.floor(total / numRows);
          const rem = total % numRows;
          const sizes = [];
          for (let r = 0; r < numRows; r++) {{
            sizes.push(base + (r < rem ? 1 : 0));
          }}
          return sizes;
        }}

        function groupConsecutiveImages(root) {{
          const MAX_PER_ROW = 3; // set to 4 to force 4-up onto one row
          const children = Array.from(root.children);
          let i = 0;
          while (i < children.length) {{
            const runItems = [];
            const runNodes = [];
            let j = i;
            while (j < children.length) {{
              const el = children[j];
              const items = extractImageItems(el);
              if (!items) break;
              runNodes.push(el);
              if (
                items.length === 1 &&
                items[0].captionHtml === null &&
                j + 1 < children.length &&
                isCaptionOnlyP(children[j + 1])
              ) {{
                items[0].captionHtml = children[j + 1].querySelector("em").innerHTML;
                runNodes.push(children[j + 1]);
                j += 1;
              }}
              for (const it of items) runItems.push(it);
              j += 1;
            }}

            if (runItems.length === 0) {{
              i += 1;
              continue;
            }}

            const frag = document.createDocumentFragment();
            if (runItems.length === 1) {{
              frag.appendChild(buildCell(runItems[0], "fig-single"));
            }} else {{
              const rowSizes = splitIntoRows(runItems.length, MAX_PER_ROW);
              let offset = 0;
              for (const sz of rowSizes) {{
                const row = document.createElement("div");
                row.className = "fig-row fig-count-" + sz;
                for (let k = 0; k < sz; k++) {{
                  row.appendChild(buildCell(runItems[offset + k], "fig-cell"));
                }}
                frag.appendChild(row);
                offset += sz;
              }}
            }}

            runNodes[0].before(frag);
            for (const n of runNodes) n.remove();
            i = j;
          }}
        }}

        const mainDoc = document.querySelector("main.study-doc");
        if (mainDoc) groupConsecutiveImages(mainDoc);


        // 1. Render LaTeX formulas via KaTeX auto-render
        if (typeof window.renderMathInElement === "function") {{
          window.renderMathInElement(document.body, {{
            delimiters: [
              {{ left: "$$", right: "$$", display: true }},
              {{ left: "\\\\[", right: "\\\\]", display: true }},
              {{ left: "\\\\(", right: "\\\\)", display: false }}
            ],
            ignoredTags: ["script", "noscript", "style", "textarea", "option", "pre", "code"],
            throwOnError: false,
            strict: "ignore"
          }});
        }}

        // 2. Render Mermaid diagrams into vector SVGs without orphan error nodes
        const blocks = Array.from(document.querySelectorAll(".mermaid-source"));
        if (blocks.length > 0 && window.mermaid) {{
          window.mermaid.initialize({{
            startOnLoad: false,
            securityLevel: "strict",
            suppressErrorRendering: true,
            theme: "base",
            fontFamily: "Inter, Segoe UI, Ubuntu, Noto Sans, sans-serif",
            themeVariables: {{
              primaryColor: "#EFF6FF",
              primaryTextColor: "#0F172A",
              primaryBorderColor: "#2563EB",
              lineColor: "#475569",
              secondaryColor: "#F8FAFC",
              tertiaryColor: "#FFFFFF",
              fontSize: "11px"
            }},
            flowchart: {{
              useMaxWidth: false,
              htmlLabels: true,
              curve: "basis",
              nodeSpacing: 24,
              rankSpacing: 30,
              padding: 8
            }},
            sequence: {{ useMaxWidth: false }}
          }});

          for (let i = 0; i < blocks.length; i++) {{
            const pre = blocks[i];
            const card = pre.closest(".mermaid-card");
            const source = pre.textContent || "";
            const renderId = "sg_mmd_" + i;
            try {{
              const out = await window.mermaid.render(renderId, source);
              card.innerHTML = out.svg;
              const svg = card.querySelector("svg");
              if (svg) {{
                svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
                const vb = svg.getAttribute("viewBox");
                if (vb) {{
                  const parts = vb.trim().split(/[\\s,]+/).map(Number);
                  if (parts.length === 4 && parts[2] > 0 && parts[3] > 0) {{
                    const natW = parts[2];
                    const natH = parts[3];
                    // Prevent tiny diagrams from blowing up, and keep tall ones within 125mm
                    const maxPxW = card.clientWidth - 24;
                    const maxPxH = 472; // ~125mm at 96dpi
                    const scale = Math.min(1, maxPxW / natW, maxPxH / natH);
                    svg.style.width = Math.round(natW * scale) + "px";
                    svg.style.height = Math.round(natH * scale) + "px";
                  }}
                }}
                svg.style.maxWidth = "100%";
                svg.style.maxHeight = "125mm";
                svg.style.margin = "0 auto";
                svg.style.display = "block";
              }}

            }} catch (err) {{
              window.__MERMAID_ERRORS += 1;
              // Clean up any orphan element Mermaid may have injected into document.body
              const stray1 = document.getElementById("d" + renderId);
              if (stray1 && !card.contains(stray1)) stray1.remove();
              const stray2 = document.getElementById(renderId);
              if (stray2 && !card.contains(stray2)) stray2.remove();
              document.querySelectorAll(`[id^="d${{renderId}}"]`).forEach(el => {{
                if (!card.contains(el)) el.remove();
              }});

              const errMsg = (err && err.message) ? err.message : String(err);
              const safeMsg = errMsg.replace(/[<>&]/g, c => ({{"<":"&lt;",">":"&gt;","&":"&amp;"}}[c]));
              const safeSrc = source.replace(/[<>&]/g, c => ({{"<":"&lt;",">":"&gt;","&":"&amp;"}}[c]));
              card.innerHTML =
                '<div class="mermaid-error">' +
                '<strong>Mermaid diagram render warning:</strong> ' + safeMsg +
                '<pre>' + safeSrc + '</pre></div>';
            }}
          }}

          // Final sweep: drop any stray Mermaid error nodes outside <main>
          Array.from(document.body.children).forEach(el => {{
            if (el.tagName === "MAIN" || el.tagName === "SCRIPT") return;
            if (
              (el.id && el.id.startsWith("dsg_mmd_")) ||
              el.querySelector("svg.error-icon") ||
              (el.textContent && el.textContent.includes("Syntax error in text"))
            ) {{
              el.remove();
            }}
          }});
        }}

        // 3. Wait for all images to load/decode before PDF export
        const allImgs = Array.from(document.querySelectorAll("img"));
        if (allImgs.length > 0) {{
          await Promise.all(allImgs.map(img => new Promise(resolve => {{
            const finish = () => {{
              if (typeof img.decode === "function") {{
                img.decode().catch(() => {{}}).finally(resolve);
              }} else {{
                resolve();
              }}
            }};
            if (img.complete) {{
              if (img.naturalWidth > 0) finish();
              else resolve();
              return;
            }}
            img.addEventListener("load", finish, {{ once: true }});
            img.addEventListener("error", resolve, {{ once: true }});
          }})));
        }}


        if (document.fonts && document.fonts.ready) {{
          await document.fonts.ready;
        }}
        await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      }} finally {{
        window.__STUDY_GUIDE_READY = true;
      }}
    }}

    renderStudyGuideAssets();
  </script>
</body>
</html>
"""
    return html_doc, all_local


def convert_md_to_pdf(
    md_path: str | Path,
    output_pdf_path: str | Path,
    *,
    progress_callback: ProgressCallback | None = None,
    title: str | None = None,
    paper_size: str = "A4",
    offline_assets_dir: str | Path | None = None,
    keep_html: bool = False,
    lang: str = "it",
    page_label: str = "Pagina",
    of_label: str = "di",
) -> Path:
    """
    Convert a Markdown study guide to a paginated, styled PDF with vector Mermaid
    diagrams, KaTeX equations, repeating table headers, and running page numbers.
    """
    src = Path(md_path).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Markdown file not found: {src}")

    dst = Path(output_pdf_path).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)
    assets_dir = Path(offline_assets_dir) if offline_assets_dir else _default_assets_dir()

    if progress_callback:
        progress_callback("Parsing Markdown, equations, and Mermaid diagrams...")

    md_text = src.read_text(encoding="utf-8")
    doc_title = title or _extract_title(md_text, src.stem.replace("_", " ").title())
    body_html, has_mermaid, has_math, pygments_css = _preprocess_and_render_markdown(md_text)

    full_html, all_local = _build_html_document(
        body_html=body_html,
        title=doc_title,
        has_mermaid=has_mermaid,
        has_math=has_math,
        pygments_css=pygments_css,
        paper_size=paper_size,
        assets_dir=assets_dir,
        lang=lang,
    )

    html_path = dst.with_suffix(".render.html")
    html_path.write_text(full_html, encoding="utf-8")

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise NotImplementedError(
            "Playwright is not installed. Run:\n"
            "  pip install playwright markdown pygments\n"
            "  python -m playwright install chromium"
        ) from exc

    header_html = (
        '<div style="width:100%; font-family:Inter,Segoe UI,sans-serif; font-size:7.5pt; '
        'color:#64748B; padding:0 16mm; display:flex; justify-content:space-between; '
        'border-bottom:0.5px solid #E2E8F0; padding-bottom:3px; margin-bottom:2px;">'
        f'<span>{html.escape(doc_title)}</span>'
        '<span>Study Guide</span>'
        "</div>"
    )
    footer_html = (
        '<div style="width:100%; font-family:Inter,Segoe UI,sans-serif; font-size:7.5pt; '
        'color:#64748B; padding:0 16mm; display:flex; justify-content:space-between; '
        'border-top:0.5px solid #E2E8F0; padding-top:3px;">'
        '<span>Generated with StudyGuide Studio</span>'
        f'<span>{html.escape(page_label)} <span class="pageNumber"></span> {html.escape(of_label)} <span class="totalPages"></span></span>'
        "</div>"
    )

    try:
        if progress_callback:
            progress_callback("Launching Chromium renderer...")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.emulate_media(media="print")
                wait_mode = "domcontentloaded" if all_local else "networkidle"
                page.goto(html_path.as_uri(), wait_until=wait_mode, timeout=60_000)

                if progress_callback:
                    progress_callback("Waiting for diagrams & math layout...")

                page.wait_for_function("window.__STUDY_GUIDE_READY === true", timeout=60_000)
                mmd_errors = page.evaluate("window.__MERMAID_ERRORS || 0")

                if progress_callback:
                    progress_callback("Exporting paginated PDF...")

                page.pdf(
                    path=str(dst),
                    format=paper_size,
                    print_background=True,
                    prefer_css_page_size=False,
                    display_header_footer=True,
                    header_template=header_html,
                    footer_template=footer_html,
                    margin={
                        "top": "19mm",
                        "bottom": "18mm",
                        "left": "16mm",
                        "right": "16mm",
                    },
                )
            finally:
                browser.close()

        if progress_callback and mmd_errors:
            progress_callback(f"PDF saved ({mmd_errors} Mermaid warning box(es) preserved)")

        return dst
    finally:
        if not keep_html and html_path.is_file():
            try:
                html_path.unlink()
            except OSError:
                pass


def _cli() -> None:
    parser = argparse.ArgumentParser(
        description="Convert a StudyGuide Studio Markdown file to a paginated PDF."
    )
    parser.add_argument("input_md", nargs="?", help="Path to input Markdown file")
    parser.add_argument("output_pdf", nargs="?", help="Path to output PDF file")
    parser.add_argument("--title", default=None, help="Override document header title")
    parser.add_argument("--paper", default="A4", help="Paper size (A4, Letter, etc.)")
    parser.add_argument("--lang", default="it", help="HTML document language (default: it)")
    parser.add_argument("--keep-html", action="store_true", help="Keep intermediate HTML file")
    parser.add_argument(
        "--download-assets",
        action="store_true",
        help="Cache Mermaid v12 + KaTeX 0.19.1 locally for offline rendering",
    )
    args = parser.parse_args()

    if args.download_assets:
        download_offline_assets(progress_callback=print)
        if not args.input_md:
            return

    if not args.input_md:
        parser.error("input_md is required unless using --download-assets alone.")

    in_path = Path(args.input_md)
    out_path = Path(args.output_pdf) if args.output_pdf else in_path.with_suffix(".pdf")
    result = convert_md_to_pdf(
        in_path,
        out_path,
        title=args.title,
        paper_size=args.paper,
        lang=args.lang,
        keep_html=args.keep_html,
        progress_callback=print,
    )
    print(f"PDF created: {result}")


if __name__ == "__main__":
    _cli()
