from __future__ import annotations

import os
import re
import tempfile
import time
from collections import Counter
from functools import lru_cache
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Protocol

from .models import PageRecord, PageStatus, RunStatus, sha256_file
from .workspace import Workspace

BackendName = Literal["auto", "pymupdf", "pypdfium2"]
CancelCheck = Callable[[], bool]
ProgressCallback = Callable[[int, int, int], None]  # (done_count, total_selected, global_page)

_CHECKPOINT_NAME = "pdf_ingest"

_STATUS_RANK: dict[PageStatus, int] = {
    PageStatus.FAILED: -1,
    PageStatus.PENDING: 0,
    PageStatus.RENDERED: 1,
    PageStatus.TEXT_EXTRACTED: 2,
    PageStatus.EXTRACTED: 3,
    PageStatus.VERIFIED: 4,
    PageStatus.QA_FLAGGED: 4,
    PageStatus.SYNTHESIZED: 5,
}

# Explicit slide/page label patterns (e.g. "Page 34", "Pag. 3", "Pagina 3", "Slide 12 / 40")
_EXPLICIT_LABEL_RE = re.compile(
    r"(?i)\b(?:page|pag\.?|pagina|slide)\s*[:#\-]?\s*(\d{1,4})(?:\s*(?:/|of|di)\s*\d{1,4})?\b"
)
# Standalone fraction like "34 / 60" or "34/60" (excludes academic years like "2025/2026")
_FRACTION_LABEL_RE = re.compile(r"^\s*(\d{1,3})\s*/\s*(\d{1,3})\s*$")
# Bare standalone slide number on its own line (excludes 4-digit years / numbers >= 1000)
_BARE_NUMBER_RE = re.compile(
    r"^\s*[-–—|•·\[\(]?\s*(\d{1,3})\s*[-–—|•·\]\)]?\s*$"
)
# Footer line ending with a separated slide number (e.g. "Project Management | 38", "PM - 34/60", "PM    44")
_TRAILING_NUMBER_RE = re.compile(
    r"(?:\t|\s{2,}|\s+[|•·–—\-]\s+)(\d{1,3})(?:\s*/\s*\d{1,3})?\s*$"
)


def _is_plausible_slide_number(num_str: str) -> bool:
    try:
        n = int(num_str)
    except ValueError:
        return False
    return 1 <= n <= 999


def normalize_extracted_text(raw: str) -> str:
    """Normalize line endings to LF, strip null bytes, and trim trailing spaces per line."""
    if not raw:
        return ""
    cleaned = raw.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in cleaned.split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def _match_label_in_line(line: str) -> str | None:
    stripped = line.strip()
    if not stripped:
        return None

    m = _EXPLICIT_LABEL_RE.search(stripped)
    if m and _is_plausible_slide_number(m.group(1)):
        return str(int(m.group(1)))

    m = _FRACTION_LABEL_RE.match(stripped)
    if m:
        num, den = int(m.group(1)), int(m.group(2))
        if 1 <= num <= den <= 999:
            return str(num)

    m = _BARE_NUMBER_RE.match(stripped)
    if m and _is_plausible_slide_number(m.group(1)):
        return str(int(m.group(1)))

    m = _TRAILING_NUMBER_RE.search(stripped)
    if m and _is_plausible_slide_number(m.group(1)):
        before = stripped[: m.start()].rstrip()
        after_char = stripped[m.end() : m.end() + 1]
        if before and after_char not in {"%", "€", "$", "£"}:
            return str(int(m.group(1)))

    return None


def detect_printed_page_label(
    text: str,
    *,
    pdf_catalog_label: str | None = None,
    global_page: int | None = None,
) -> tuple[str | None, str | None]:
    """Return (printed_page_label, source) where source is 'pdf_label', 'footer', or 'header'.

    Fused slide decks typically lack meaningful catalog /PageLabels (or reset to 1..N),
    so footer/header heuristics run whenever catalog labels are absent or match global_page.
    """
    cat = (pdf_catalog_label or "").strip() or None
    if cat is not None and (global_page is None or cat != str(global_page)):
        return cat, "pdf_label"

    non_empty = [ln for ln in text.split("\n") if ln.strip()]
    n = len(non_empty)
    if n == 1:
        hit = _match_label_in_line(non_empty[0])
        if hit is not None:
            return hit, "footer"
    elif n >= 2:
        # Footer pass: up to last 3 lines, never stealing line 0 from header on short slides
        footer_start = max(1, n - 3)
        for i in range(n - 1, footer_start - 1, -1):
            hit = _match_label_in_line(non_empty[i])
            if hit is not None:
                return hit, "footer"

        # Header pass: line 0, and line 1 when slide has enough body lines not to overlap footer
        header_end = 2 if n >= 5 else 1
        for i in range(header_end):
            hit = _match_label_in_line(non_empty[i])
            if hit is not None:
                return hit, "header"

    if cat is not None:
        return cat, "pdf_label"
    return None, None


def _atomic_write_text(path: Path, text: str) -> None:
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


def _atomic_save_png_from_pil(pil_img: Any, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        pil_img.save(str(tmp_path), format="PNG")
        os.replace(tmp_path, target)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _crop_normalized(pil_img: Any, bbox: tuple[float, float, float, float]) -> Any:
    x0, y0, x1, y1 = bbox
    if not (0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0):
        raise ValueError(f"bbox must satisfy 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1, got {bbox}")
    w, h = pil_img.size
    px_box = (
        max(0, int(round(x0 * w))),
        max(0, int(round(y0 * h))),
        min(w, int(round(x1 * w))),
        min(h, int(round(y1 * h))),
    )
    if px_box[2] <= px_box[0] or px_box[3] <= px_box[1]:
        raise ValueError(f"Empty crop region {px_box} for image size {(w, h)}")
    return pil_img.crop(px_box)


class _PdfBackend(Protocol):
    name: str
    total_pages: int

    def extract_text(self, page_index: int) -> str: ...
    def get_catalog_label(self, page_index: int) -> str | None: ...
    def render_page_png(
        self,
        page_index: int,
        target: Path,
        *,
        dpi: int,
        bbox: tuple[float, float, float, float] | None = None,
    ) -> None: ...
    def close(self) -> None: ...


def _load_pypdf_catalog_labels(pdf_path: Path) -> list[str] | None:
    """Return PDF /PageLabels list only if the PDF catalog explicitly defines /PageLabels."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return None
    try:
        reader = PdfReader(str(pdf_path))
        root = reader.trailer.get("/Root")
        if root is None:
            return None
        root_obj = root.get_object()
        if "/PageLabels" not in root_obj:
            return None
        labels = list(reader.page_labels)
        return labels if labels else None
    except Exception:
        return None


class _PyMuPDFBackend:
    name = "pymupdf"

    def __init__(self, pdf_path: Path) -> None:
        try:
            import pymupdf as fitz  # type: ignore[import-not-found]
        except ImportError:
            import fitz  # type: ignore[import-not-found]

        self._fitz = fitz
        self._doc = fitz.open(str(pdf_path))
        self.total_pages = len(self._doc)

    def extract_text(self, page_index: int) -> str:
        page = self._doc.load_page(page_index)
        raw = page.get_text("text", sort=True)
        return normalize_extracted_text(raw)

    def get_catalog_label(self, page_index: int) -> str | None:
        page = self._doc.load_page(page_index)
        label = page.get_label()
        return label.strip() if isinstance(label, str) and label.strip() else None

    def render_page_png(
        self,
        page_index: int,
        target: Path,
        *,
        dpi: int,
        bbox: tuple[float, float, float, float] | None = None,
    ) -> None:
        page = self._doc.load_page(page_index)
        clip = None
        if bbox is not None:
            x0, y0, x1, y1 = bbox
            if not (0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0):
                raise ValueError(f"bbox must satisfy 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1, got {bbox}")
            r = page.rect
            clip = self._fitz.Rect(
                r.x0 + x0 * r.width,
                r.y0 + y0 * r.height,
                r.x0 + x1 * r.width,
                r.y0 + y1 * r.height,
            )

        pix = page.get_pixmap(dpi=dpi, clip=clip, alpha=False)
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
        os.close(fd)
        tmp_path = Path(tmp_name)
        try:
            pix.save(str(tmp_path), output="png")
            os.replace(tmp_path, target)
        except Exception:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
            raise

    def close(self) -> None:
        self._doc.close()


class _PyPdfium2Backend:
    name = "pypdfium2"

    def __init__(self, pdf_path: Path) -> None:
        import pypdfium2 as pdfium  # type: ignore[import-not-found]

        self._pdf = pdfium.PdfDocument(str(pdf_path))
        self.total_pages = len(self._pdf)
        self._catalog_labels = _load_pypdf_catalog_labels(pdf_path)

    def extract_text(self, page_index: int) -> str:
        page = self._pdf[page_index]
        textpage = None
        try:
            textpage = page.get_textpage()
            raw = textpage.get_text_range()
            return normalize_extracted_text(raw)
        finally:
            if textpage is not None:
                textpage.close()
            page.close()

    def get_catalog_label(self, page_index: int) -> str | None:
        if self._catalog_labels and 0 <= page_index < len(self._catalog_labels):
            lbl = self._catalog_labels[page_index]
            return lbl.strip() if lbl and lbl.strip() else None
        return None

    def render_page_png(
        self,
        page_index: int,
        target: Path,
        *,
        dpi: int,
        bbox: tuple[float, float, float, float] | None = None,
    ) -> None:
        scale = float(dpi) / 72.0
        page = self._pdf[page_index]
        bitmap = None
        pil_img = None
        try:
            bitmap = page.render(scale=scale)
            pil_img = bitmap.to_pil()
            if pil_img.mode not in ("RGB", "L"):
                pil_img = pil_img.convert("RGB")
            if bbox is not None:
                pil_img = _crop_normalized(pil_img, bbox)
            _atomic_save_png_from_pil(pil_img, target)
        finally:
            if pil_img is not None:
                pil_img.close()
            if bitmap is not None:
                bitmap.close()
            page.close()

    def close(self) -> None:
        self._pdf.close()


def _open_backend(pdf_path: Path, backend: BackendName = "auto") -> _PdfBackend:
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if backend == "auto":
        order = ["pymupdf", "pypdfium2"]
    elif backend in ("pymupdf", "pypdfium2"):
        order = [backend]
    else:
        raise ValueError(f"Unsupported backend: {backend!r} (expected 'auto', 'pymupdf', or 'pypdfium2')")

    errors: list[str] = []
    for candidate in order:
        try:
            if candidate == "pymupdf":
                return _PyMuPDFBackend(pdf_path)
            return _PyPdfium2Backend(pdf_path)
        except ImportError as exc:
            errors.append(f"{candidate}: {exc}")

    raise RuntimeError(
        "No PDF rendering backend available. Install either 'pymupdf' or 'pypdfium2' (+ 'pillow'). "
        f"Attempts: {'; '.join(errors)}"
    )


@dataclass
class PdfInfo:
    path: Path
    total_pages: int
    backend: str
    has_explicit_page_labels: bool


@dataclass
class IngestResult:
    backend: str
    render_dpi: int
    total_selected: int
    processed_pages: int = 0
    skipped_pages: int = 0
    failed_pages: list[int] = field(default_factory=list)
    low_text_pages: list[int] = field(default_factory=list)
    label_sources: dict[str, int] = field(default_factory=dict)
    cancelled: bool = False
    elapsed_seconds: float = 0.0


def probe_pdf_info(pdf_path: Path, *, backend: BackendName = "auto") -> PdfInfo:
    """Inspect a PDF's page count and catalog /PageLabels presence without rendering."""
    resolved = Path(pdf_path).resolve()
    doc = _open_backend(resolved, backend=backend)
    try:
        has_labels = any(
            doc.get_catalog_label(i) is not None for i in range(min(5, doc.total_pages))
        )
        return PdfInfo(
            path=resolved,
            total_pages=doc.total_pages,
            backend=doc.name,
            has_explicit_page_labels=has_labels,
        )
    finally:
        doc.close()


def render_single_page(
    pdf_path: Path,
    global_page: int,
    output_path: Path,
    *,
    dpi: int = 300,
    bbox: tuple[float, float, float, float] | None = None,
    backend: BackendName = "auto",
) -> Path:
    """Render one 1-based global PDF page (or normalized top-left bbox crop) to PNG."""
    if global_page < 1:
        raise ValueError(f"global_page must be >= 1, got {global_page}")
    doc = _open_backend(Path(pdf_path).resolve(), backend=backend)
    try:
        if global_page > doc.total_pages:
            raise IndexError(f"global_page {global_page} out of range for {doc.total_pages}-page PDF")
        target = Path(output_path).resolve()
        doc.render_page_png(global_page - 1, target, dpi=dpi, bbox=bbox)
        return target
    finally:
        doc.close()


def _artifact_is_valid(ws: Workspace, relpath: str | None, expected_sha: str | None) -> bool:
    if not relpath or not expected_sha:
        return False
    p = ws.resolve_relpath(relpath)
    return p.is_file() and sha256_file(p) == expected_sha


def _advance_status(current: PageStatus, target: PageStatus, *, force: bool) -> PageStatus:
    if force:
        return target
    if _STATUS_RANK.get(current, 0) > _STATUS_RANK.get(target, 0):
        return current
    return target


def ingest_pdf(
    ws: Workspace,
    *,
    dpi: int | None = None,
    backend: BackendName = "auto",
    pages: list[int] | None = None,
    force: bool = False,
    verify_pdf_sha: bool = True,
    low_text_threshold: int = 40,
    fail_fast: bool = False,
    is_cancelled: CancelCheck | None = None,
    progress_callback: ProgressCallback | None = None,
) -> IngestResult:
    """Render per-page PNGs, extract native text, and detect printed slide labels.

    Processes strictly one page at a time to keep RAM bounded on large decks.
    Fully resumable: valid artifacts with matching SHA-256 and DPI are skipped unless force=True.
    """
    t0 = time.monotonic()
    pdf_path = Path(ws.manifest.source_pdf_path).resolve()
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Source PDF missing: {pdf_path}")

    if verify_pdf_sha:
        actual_sha = sha256_file(pdf_path)
        if actual_sha != ws.manifest.source_pdf_sha256:
            raise ValueError(
                f"Source PDF SHA-256 mismatch for run '{ws.manifest.run_id}': "
                f"expected {ws.manifest.source_pdf_sha256[:12]}..., got {actual_sha[:12]}..."
            )

    render_dpi = max(72, int(dpi if dpi is not None else ws.manifest.config.render_dpi))
    prev_cp = ws.get_checkpoint(_CHECKPOINT_NAME) or {}
    page_dpis: dict[str, int] = dict(prev_cp.get("page_dpis", {}))

    if pages is None:
        selected = list(ws.manifest.selected_pages)
    else:
        selected = sorted({int(p) for p in pages})
        for p in selected:
            if not (1 <= p <= ws.manifest.total_pages):
                raise ValueError(f"Requested page {p} outside [1, {ws.manifest.total_pages}]")

    ws.set_status(RunStatus.RUNNING, active_phase="pdf_ingest")
    doc = _open_backend(pdf_path, backend=backend)
    result = IngestResult(
        backend=doc.name,
        render_dpi=render_dpi,
        total_selected=len(selected),
    )

    try:
        if doc.total_pages != ws.manifest.total_pages:
            raise ValueError(
                f"PDF page count mismatch: manifest has {ws.manifest.total_pages}, PDF has {doc.total_pages}"
            )

        for idx, global_page in enumerate(selected, start=1):
            if is_cancelled is not None and is_cancelled():
                result.cancelled = True
                ws.set_status(RunStatus.CANCELLED, active_phase="pdf_ingest")
                break

            page_rec = ws.get_page(global_page) or PageRecord(global_page=global_page)
            img_path = ws.page_image_path(global_page, ext="png")
            txt_path = ws.page_text_path(global_page)

            recorded_dpi = page_dpis.get(str(global_page))
            dpi_ok = recorded_dpi == render_dpi
            img_ok = (not force) and dpi_ok and _artifact_is_valid(ws, page_rec.image_path, page_rec.image_sha256)
            txt_ok = (not force) and _artifact_is_valid(ws, page_rec.text_path, page_rec.text_sha256)

            if img_ok and txt_ok and page_rec.status != PageStatus.FAILED:
                if page_rec.char_count < low_text_threshold:
                    result.low_text_pages.append(global_page)
                result.skipped_pages += 1
                if progress_callback is not None:
                    progress_callback(idx, len(selected), global_page)
                continue

            try:
                page_index = global_page - 1

                if not img_ok:
                    doc.render_page_png(page_index, img_path, dpi=render_dpi)
                    page_rec.image_path = ws.to_relpath(img_path)
                    page_rec.image_sha256 = sha256_file(img_path)
                    page_dpis[str(global_page)] = render_dpi
                    page_rec.status = _advance_status(page_rec.status, PageStatus.RENDERED, force=force)
                    page_rec.last_error = None
                    ws.upsert_page(page_rec)

                if not txt_ok:
                    text = doc.extract_text(page_index)
                    _atomic_write_text(txt_path, text)
                    cat_label = doc.get_catalog_label(page_index)
                    printed_label, label_src = detect_printed_page_label(
                        text,
                        pdf_catalog_label=cat_label,
                        global_page=global_page,
                    )

                    page_rec.text_path = ws.to_relpath(txt_path)
                    page_rec.text_sha256 = sha256_file(txt_path)
                    page_rec.char_count = len(text)
                    page_rec.printed_page_label = printed_label
                    page_rec.status = _advance_status(page_rec.status, PageStatus.TEXT_EXTRACTED, force=force)
                    page_rec.last_error = None
                    ws.upsert_page(page_rec)

                    if label_src is not None:
                        result.label_sources[label_src] = result.label_sources.get(label_src, 0) + 1
                else:
                    text = (
                        ws.resolve_relpath(page_rec.text_path).read_text(encoding="utf-8")
                        if page_rec.text_path
                        else ""
                    )

                if len(text) < low_text_threshold:
                    result.low_text_pages.append(global_page)
                result.processed_pages += 1

            except Exception as exc:
                page_rec.retry_count += 1
                page_rec.status = PageStatus.FAILED
                page_rec.last_error = f"{type(exc).__name__}: {exc}"
                ws.upsert_page(page_rec)
                result.failed_pages.append(global_page)
                if fail_fast:
                    ws.set_status(RunStatus.FAILED, active_phase="pdf_ingest")
                    raise

            if progress_callback is not None:
                progress_callback(idx, len(selected), global_page)
    finally:
        doc.close()

    result.elapsed_seconds = round(time.monotonic() - t0, 3)

    if ws.manifest.config.render_dpi != render_dpi:
        ws.manifest.config.render_dpi = render_dpi
        ws.save_manifest()

    ws.set_checkpoint(
        _CHECKPOINT_NAME,
        {
            "backend": result.backend,
            "render_dpi": result.render_dpi,
            "page_dpis": page_dpis,
            "total_selected": result.total_selected,
            "processed_pages": result.processed_pages,
            "skipped_pages": result.skipped_pages,
            "failed_pages": result.failed_pages,
            "low_text_pages": result.low_text_pages,
            "label_sources": result.label_sources,
            "cancelled": result.cancelled,
            "elapsed_seconds": result.elapsed_seconds,
        },
    )

    return result


@dataclass(frozen=True)
class ImageCandidate:
    id: str
    bbox: tuple[float, float, float, float]  # normalized [x0, y0, x1, y1] top-left
    width_px: int
    height_px: int
    xref: int


def _rect_iou(
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
) -> float:
    ix0 = max(a[0], b[0])
    iy0 = max(a[1], b[1])
    ix1 = min(a[2], b[2])
    iy1 = min(a[3], b[3])
    inter = max(0.0, ix1 - ix0) * max(0.0, iy1 - iy0)
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, (a[2] - a[0]) * (a[3] - a[1]))
    area_b = max(0.0, (b[2] - b[0]) * (b[3] - b[1]))
    denom = area_a + area_b - inter
    return inter / denom if denom > 0.0 else 0.0


def _smask_fractions(doc: Any, pymupdf_mod: Any, smask_xref: int) -> tuple[float, float] | None:
    """Return sampled (transparent_frac, semi_transparent_frac) from an smask, or None."""
    try:
        sp = pymupdf_mod.Pixmap(doc, smask_xref)
        if sp.n != 1:
            return None
        samples = sp.samples_mv if hasattr(sp, "samples_mv") else sp.samples
        total = len(samples)
        if total == 0:
            return None
        step = max(1, total // 10_000)
        sampled = samples[::step]
        n = len(sampled)
        trans = 0
        semi = 0
        for v in sampled:
            if v == 0:
                trans += 1
            elif v < 255:
                semi += 1
        return trans / n, semi / n
    except Exception:
        return None


@lru_cache(maxsize=4)
def _extract_pdf_image_candidates_cached(
    pdf_path_str: str,
    mtime_ns: int,
    file_size: int,
) -> dict[int, tuple[ImageCandidate, ...]]:
    del mtime_ns, file_size
    try:
        import pymupdf  # type: ignore[import-not-found]
    except ImportError:
        return {}

    pdf_path = Path(pdf_path_str)
    if not pdf_path.is_file():
        return {}

    doc = pymupdf.open(pdf_path)
    try:
        total_pages = len(doc)
        if total_pages == 0:
            return {}

        xref_pages: Counter[int] = Counter()
        smask_cache: dict[int, tuple[float, float] | None] = {}
        raw_by_page: dict[int, list[dict[str, Any]]] = {}

        for pno in range(total_pages):
            page = doc[pno]
            pr = page.rect
            pw, ph = float(pr.width), float(pr.height)
            if pw <= 0.0 or ph <= 0.0:
                continue

            text_rects = [
                pymupdf.Rect(b[:4])
                for b in page.get_text("blocks")
                if len(b) >= 7 and b[6] == 0 and str(b[4]).strip()
            ]
            seen_xrefs: set[int] = set()
            items: list[dict[str, Any]] = []

            for img in page.get_images(full=True):
                xref = int(img[0])
                smask = int(img[1]) if len(img) > 1 else 0
                iw = int(img[2]) if len(img) > 2 else 0
                ih = int(img[3]) if len(img) > 3 else 0
                rects = page.get_image_rects(xref)
                if not rects:
                    continue
                if xref not in seen_xrefs:
                    xref_pages[xref] += 1
                    seen_xrefs.add(xref)

                for rc in rects:
                    x0 = max(0.0, min(1.0, (float(rc.x0) - float(pr.x0)) / pw))
                    y0 = max(0.0, min(1.0, (float(rc.y0) - float(pr.y0)) / ph))
                    x1 = max(0.0, min(1.0, (float(rc.x1) - float(pr.x0)) / pw))
                    y1 = max(0.0, min(1.0, (float(rc.y1) - float(pr.y0)) / ph))
                    bw = x1 - x0
                    bh = y1 - y0
                    area = bw * bh
                    if bw < 0.03 or bh < 0.03 or area < 0.004:
                        continue

                    rc_area = max(float(rc.get_area()), 1e-9)
                    overlap = 0.0
                    txt_hit = 0
                    for tr in text_rects:
                        inter_rc = rc & tr
                        if not inter_rc.is_empty:
                            txt_hit += 1
                            overlap += float(inter_rc.get_area())
                    txt_cov = min(1.0, overlap / rc_area)

                    items.append(
                        {
                            "xref": xref,
                            "smask": smask,
                            "iw": iw,
                            "ih": ih,
                            "bbox": (round(x0, 4), round(y0, 4), round(x1, 4), round(y1, 4)),
                            "area": area,
                            "txt_hit": txt_hit,
                            "txt_cov": txt_cov,
                        }
                    )

            raw_by_page[pno + 1] = items

        result: dict[int, tuple[ImageCandidate, ...]] = {}
        for global_page, items in raw_by_page.items():
            filtered: list[dict[str, Any]] = []
            for item in items:
                xref = item["xref"]
                page_count = xref_pages[xref]
                if page_count >= 3 and (page_count == total_pages or page_count / total_pages >= 0.25):
                    continue
                if total_pages == 2 and page_count == 2 and item["area"] <= 0.15:
                    continue

                smask = item["smask"]
                if smask and item["txt_hit"] >= 1 and item["txt_cov"] >= 0.12:
                    if smask not in smask_cache:
                        smask_cache[smask] = _smask_fractions(doc, pymupdf, smask)
                    fracs = smask_cache[smask]
                    if fracs is not None:
                        trans, semi = fracs
                        if (semi >= 0.85 and trans <= 0.20) or (trans >= 0.50 and item["txt_cov"] >= 0.25):
                            continue

                filtered.append(item)

            filtered.sort(
                key=lambda it: (0 if it["smask"] == 0 else 1, -(it["iw"] * it["ih"]), -it["area"])
            )
            deduped: list[dict[str, Any]] = []
            for item in filtered:
                if any(_rect_iou(item["bbox"], kept["bbox"]) > 0.90 for kept in deduped):
                    continue
                deduped.append(item)

            deduped.sort(key=lambda it: (round(it["bbox"][1] * 20), it["bbox"][0]))
            candidates = tuple(
                ImageCandidate(
                    id=f"c{i}",
                    bbox=it["bbox"],
                    width_px=it["iw"],
                    height_px=it["ih"],
                    xref=it["xref"],
                )
                for i, it in enumerate(deduped, start=1)
            )
            if candidates:
                result[global_page] = candidates
        return result
    finally:
        doc.close()


def extract_pdf_image_candidates(pdf_path: Path) -> dict[int, list[ImageCandidate]]:
    """Return {1-based global_page: [ImageCandidate, ...]} for non-chrome embedded images."""
    resolved = pdf_path.resolve()
    if not resolved.is_file():
        return {}
    st = resolved.stat()
    cached = _extract_pdf_image_candidates_cached(str(resolved), st.st_mtime_ns, st.st_size)
    return {p: list(cands) for p, cands in cached.items()}


def render_candidate_overlay_png(
    page_png: Path,
    candidates: list[ImageCandidate],
    *,
    max_width: int = 1600,
) -> Path:
    """Create a temporary PNG copy of page_png with high-contrast c1/c2/... boxes."""
    from PIL import Image, ImageDraw, ImageFont  # type: ignore[import-not-found]

    palette = ("#FF1744", "#00E676", "#00B0FF", "#FF9100", "#D500F9", "#FFEA00")
    with Image.open(page_png) as src:
        img = src.convert("RGB")
    if img.width > max_width:
        scale = max_width / img.width
        resampling = getattr(Image, "Resampling", Image).LANCZOS
        img = img.resize((max_width, max(1, int(round(img.height * scale)))), resampling)

    w, h = img.size
    draw = ImageDraw.Draw(img)
    stroke = max(4, int(round(min(w, h) * 0.006)))
    font_size = max(20, int(round(min(w, h) * 0.048)))
    try:
        font = ImageFont.load_default(size=font_size)
    except TypeError:
        font = ImageFont.load_default()

    for idx, cand in enumerate(candidates):
        col = palette[idx % len(palette)]
        x0 = max(0, min(w - 1, int(round(cand.bbox[0] * w))))
        y0 = max(0, min(h - 1, int(round(cand.bbox[1] * h))))
        x1 = max(x0 + 1, min(w - 1, int(round(cand.bbox[2] * w))))
        y1 = max(y0 + 1, min(h - 1, int(round(cand.bbox[3] * h))))
        draw.rectangle([x0, y0, x1, y1], outline=col, width=stroke)

        label = cand.id
        tb = draw.textbbox((0, 0), label, font=font)
        tw = tb[2] - tb[0]
        th = tb[3] - tb[1]
        pad_x = max(6, font_size // 4)
        pad_y = max(4, font_size // 6)
        bx0 = min(max(x0 + stroke, 0), max(0, w - tw - 2 * pad_x - 2))
        by0 = min(max(y0 + stroke, 0), max(0, h - th - 2 * pad_y - 2))
        bx1 = bx0 + tw + 2 * pad_x
        by1 = by0 + th + 2 * pad_y
        draw.rectangle([bx0, by0, bx1, by1], fill="#000000", outline=col, width=max(2, stroke // 2))
        draw.text((bx0 + pad_x - tb[0], by0 + pad_y - tb[1]), label, fill=col, font=font)

    fd, tmp_name = tempfile.mkstemp(prefix="overlay_", suffix=".png")
    os.close(fd)
    tmp_path = Path(tmp_name)
    img.save(tmp_path, format="PNG")
    return tmp_path
