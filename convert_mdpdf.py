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
_CURRENCY_LIKE_RE = re.compile(r"^\d[\d,.\s]*(?:[-–—/]|to|and|or)?\s*$", re.IGNORECASE)
_IMAGE_NEEDED_RE = re.compile(
    r"<blockquote>\s*<p>\s*<strong>\[\s*IMAGE\s+NEEDED\s*[—–-]\s*(.*?)\s*\]</strong>\s*</p>\s*</blockquote>",
    re.IGNORECASE | re.DOTALL,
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

    # Pull referenced woff2 fonts so equations render offline cleanly
    css_text = (katex_dir / "katex.min.css").read_text(encoding="utf-8")
    font_files = sorted(set(re.findall(r"fonts/(KaTeX_[A-Za-z0-9_-]+\.woff2)", css_text)))
    for fname in font_files:
        dest = fonts_dir / fname
        if not dest.is_file():
            _fetch(f"{KATEX_BASE_CDN}/fonts/{fname}", dest)

    if progress_callback:
        progress_callback(f"Cached offline assets in {root}")
    return root


def _render_code_block(code: str, lang: str) -> str:
    clean_lang = (lang.strip().split()[0].lower() if lang.strip() else "")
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
    Convert Markdown to HTML while protecting Mermaid diagrams, code blocks,
    inline code, and LaTeX math from parser corruption or currency collisions.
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

    # 1. Upgrade chunk markers (<!-- Pages X–Y -->) into subtle page-range dividers
    def _replace_chunk_comment(m: re.Match[str]) -> str:
        label = html.escape(m.group(1).strip())
        return _stash(
            f'<div class="chunk-marker"><span>Source Pages {label}</span></div>',
            block=True,
        )

    text = _CHUNK_COMMENT_RE.sub(_replace_chunk_comment, md_text)

    # 2. Extract fenced code blocks (Mermaid + highlighted code)
    def _replace_fence(m: re.Match[str]) -> str:
        nonlocal has_mermaid
        info = m.group("info").strip()
        lang = info.split()[0].lower() if info else ""
        body = m.group("body").rstrip("\n")
        if lang == "mermaid":
            has_mermaid = True
            escaped = html.escape(body)
            return _stash(
                '<figure class="mermaid-card">'
                f'<pre class="mermaid-source">{escaped}</pre>'
                "</figure>",
                block=True,
            )
        return _stash(_render_code_block(body, info), block=True)

    text = _FENCE_RE.sub(_replace_fence, text)

    # 3. Extract inline code spans so $VAR inside code is never parsed as math
    def _replace_inline_code(m: re.Match[str]) -> str:
        return _stash(f"<code>{html.escape(m.group(2))}</code>", block=False)

    text = _INLINE_CODE_RE.sub(_replace_inline_code, text)

    # 4. Extract display math blocks ($$...$$ and \[...\])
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

    # 5. Extract inline math (\(...\) and currency-safe $...$)
    def _replace_inline_paren(m: re.Match[str]) -> str:
        nonlocal has_math
        has_math = True
        expr = html.escape(m.group(1).strip())
        return _stash(f'<span class="math-inline">\\({expr}\\)</span>', block=False)

    def _replace_inline_dollar(m: re.Match[str]) -> str:
        nonlocal has_math
        raw_inner = m.group(1)
        if _CURRENCY_LIKE_RE.match(raw_inner):
            return m.group(0)
        has_math = True
        expr = html.escape(raw_inner.strip())
        return _stash(f'<span class="math-inline">\\({expr}\\)</span>', block=False)

    text = _INLINE_PAREN_RE.sub(_replace_inline_paren, text)
    text = _INLINE_DOLLAR_RE.sub(_replace_inline_dollar, text)

    # 6. Render remaining Markdown (tables, TOC-friendly IDs, lists, footnotes, etc.)
    rendered = markdown.markdown(
        text,
        extensions=["tables", "toc", "sane_lists", "def_list", "admonition", "smarty"],
        extension_configs={
            "toc": {"permalink": False},
        },
        output_format="html5",
    )

    # 7. Restore placeholders cleanly (unwrap <p> around block elements for valid HTML5)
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

    # 8. Style "> **[IMAGE NEEDED - Page X: ...]**" callouts into clean figure boxes
    def _upgrade_image_callout(m: re.Match[str]) -> str:
        desc = m.group(1).strip()
        return (
            '<div class="image-needed-card">'
            '<div class="image-needed-tag">FIGURE REFERENCE</div>'
            f'<div class="image-needed-body">{desc}</div>'
            "</div>"
        )

    rendered = _IMAGE_NEEDED_RE.sub(_upgrade_image_callout, rendered)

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

/* ---- Tables (Repeat Header Across Pages, Never Split Rows) ---- */
table {{
  width: 100%;
  border-collapse: collapse;
  margin: 0.8em 0 1.0em 0;
  font-size: 8.8pt;
  border: 1px solid var(--border);
  border-radius: 6px;
  overflow: hidden;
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
}}

td {{
  padding: 5.5px 9px;
  vertical-align: top;
  border-bottom: 1px solid var(--border-soft);
  border-right: 1px solid var(--border-soft);
}}

th:last-child, td:last-child {{
  border-right: none;
}}

tbody tr:nth-child(even) {{
  background: var(--surface);
}}

tbody tr:last-child td {{
  border-bottom: none;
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
  margin: 0.8em 0;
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

/* ---- Mermaid Diagram Cards (Atomic, Scaled to Fit Page) ---- */
.mermaid-card {{
  margin: 0.9em 0 1.0em 0;
  padding: 12px 14px;
  background: #FFFFFF;
  border: 1px solid var(--border);
  border-radius: 10px;
  text-align: center;
  break-inside: avoid;
  page-break-inside: avoid;
}}

.mermaid-card svg {{
  max-width: 100% !important;
  max-height: 230mm;
  height: auto !important;
  width: auto !important;
  display: block;
  margin: 0 auto;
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
) -> tuple[str, str]:
    """Return (head_tags, script_tags), preferring local cached assets over CDN."""
    head_parts: list[str] = []
    script_parts: list[str] = []

    if has_math:
        local_katex = assets_dir / "katex"
        if (local_katex / "katex.min.css").is_file() and (local_katex / "katex.min.js").is_file():
            head_parts.append(f'<link rel="stylesheet" href="{(local_katex / "katex.min.css").as_uri()}">')
            script_parts.append(f'<script src="{(local_katex / "katex.min.js").as_uri()}"></script>')
            script_parts.append(f'<script src="{(local_katex / "auto-render.min.js").as_uri()}"></script>')
        else:
            head_parts.append(f'<link rel="stylesheet" href="{KATEX_BASE_CDN}/katex.min.css">')
            script_parts.append(f'<script src="{KATEX_BASE_CDN}/katex.min.js"></script>')
            script_parts.append(f'<script src="{KATEX_BASE_CDN}/contrib/auto-render.min.js"></script>')

    if has_mermaid:
        local_mmd = assets_dir / "mermaid" / "mermaid.min.js"
        if local_mmd.is_file():
            script_parts.append(f'<script src="{local_mmd.as_uri()}"></script>')
        else:
            script_parts.append(f'<script src="{MERMAID_CDN}"></script>')

    return "\n".join(head_parts), "\n".join(script_parts)


def _build_html_document(
    body_html: str,
    title: str,
    has_mermaid: bool,
    has_math: bool,
    pygments_css: str,
    paper_size: str,
    assets_dir: Path,
) -> str:
    head_assets, script_assets = _build_asset_tags(has_mermaid, has_math, assets_dir)
    css = _build_css(pygments_css, paper_size)

    return f"""<!DOCTYPE html>
<html lang="en">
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

        // 1. Render LaTeX formulas via KaTeX auto-render
        if (typeof window.renderMathInElement === "function") {{
          window.renderMathInElement(document.body, {{
            delimiters: [
              {{ left: "$$", right: "$$", display: true }},
              {{ left: "\\\\[", right: "\\\\]", display: true }},
              {{ left: "\\\\(", right: "\\\\)", display: false }}
            ],
            throwOnError: false,
            strict: "ignore"
          }});
        }}

        // 2. Render Mermaid diagrams into vector SVGs with isolated error fallback
        const blocks = Array.from(document.querySelectorAll(".mermaid-source"));
        if (blocks.length > 0 && window.mermaid) {{
          window.mermaid.initialize({{
            startOnLoad: false,
            securityLevel: "strict",
            theme: "base",
            fontFamily: "Inter, Segoe UI, Ubuntu, Noto Sans, sans-serif",
            themeVariables: {{
              primaryColor: "#EFF6FF",
              primaryTextColor: "#0F172A",
              primaryBorderColor: "#2563EB",
              lineColor: "#475569",
              secondaryColor: "#F8FAFC",
              tertiaryColor: "#FFFFFF",
              fontSize: "13px"
            }},
            flowchart: {{ useMaxWidth: true, htmlLabels: true, curve: "basis" }},
            sequence: {{ useMaxWidth: true }}
          }});

          for (let i = 0; i < blocks.length; i++) {{
            const pre = blocks[i];
            const card = pre.closest(".mermaid-card");
            const source = pre.textContent || "";
            try {{
              const out = await window.mermaid.render("sg_mmd_" + i, source);
              card.innerHTML = out.svg;
              const svg = card.querySelector("svg");
              if (svg) {{
                svg.removeAttribute("height");
                svg.style.maxWidth = "100%";
                svg.style.maxHeight = "230mm";
                svg.style.height = "auto";
              }}
            }} catch (err) {{
              window.__MERMAID_ERRORS += 1;
              const errMsg = (err && err.message) ? err.message : String(err);
              const safeMsg = errMsg.replace(/[<>&]/g, c => ({{"<":"&lt;",">":"&gt;","&":"&amp;"}}[c]));
              const safeSrc = source.replace(/[<>&]/g, c => ({{"<":"&lt;",">":"&gt;","&":"&amp;"}}[c]));
              card.innerHTML =
                '<div class="mermaid-error">' +
                '<strong>Mermaid diagram render warning:</strong> ' + safeMsg +
                '<pre>' + safeSrc + '</pre></div>';
            }}
          }}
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


def convert_md_to_pdf(
    md_path: str | Path,
    output_pdf_path: str | Path,
    *,
    progress_callback: ProgressCallback | None = None,
    title: str | None = None,
    paper_size: str = "A4",
    offline_assets_dir: str | Path | None = None,
    keep_html: bool = False,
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

    full_html = _build_html_document(
        body_html=body_html,
        title=doc_title,
        has_mermaid=has_mermaid,
        has_math=has_math,
        pygments_css=pygments_css,
        paper_size=paper_size,
        assets_dir=assets_dir,
    )

    html_path = dst.with_suffix(".render.html")
    html_path.write_text(full_html, encoding="utf-8")

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise NotImplementedError(
            "Playwright is not installed. Run:\n"
            "  pip install playwright markdown pymgments\n"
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
        '<span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span>'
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
                page.goto(html_path.as_uri(), wait_until="networkidle", timeout=60_000)

                if progress_callback:
                    progress_callback("Waiting for diagrams & math layout...")

                page.wait_for_function("window.__STUDY_GUIDE_READY === true", timeout=60_000)
                mmd_errors = page.evaluate("window.__MERMAID_ERRORS || 0")

                if progress_callback:
                    progress_callback("Exporting paginated PDF...")

                # Prefer Playwright explicit margins so display_header_footer boxes align cleanly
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
        keep_html=args.keep_html,
        progress_callback=print,
    )
    print(f"PDF created: {result}")


if __name__ == "__main__":
    _cli()
