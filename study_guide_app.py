from __future__ import annotations

import gc
import importlib
import importlib.util
import shutil
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from pypdf import PdfReader
from PySide6.QtCore import (
    QEvent,
    QPoint,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QThread,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QDesktopServices,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFont,
    QFontMetrics,
    QIcon,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizeGrip,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
    QAbstractSpinBox,
    QSizePolicy,
)

from process_book import (
    DEFAULT_MEDIA_RESOLUTION,
    DEFAULT_MODEL,
    DEFAULT_PROMPT,
    DEFAULT_THINKING_LEVEL,
    INPUT_COST_PER_1M,
    OUTPUT_COST_PER_1M,
    ProcessCancelledError,
    default_progress_state,
    load_progress,
    process_book,
    redact_secret,
    reset_progress_all,
    reset_progress_pages,
)

from engine.models import sha256_file
from engine_adapter import (
    EngineWorker,
    delete_v2_run_workspace,
    empty_v2_snapshot,
    load_v2_snapshot_for_pdf,
    reset_v2_pages_keep_usage,
)

try:
    from pdf_fuser import PdfFuserWindow
except ImportError:
    PdfFuserWindow = None

# ---------------------------------------------------------------------------
# Configuration Flags
# ---------------------------------------------------------------------------
USE_TRANSLUCENT_FRAME = True      # Set False if WSLg draws dark frame corners
SHADOW_MARGIN = 16 if USE_TRANSLUCENT_FRAME else 0

PREFER_EXTERNAL_FUSER_EXE = False # True = always launch PDF Fuser.exe externally
ALLOW_EXTERNAL_CONVERTER = True   # True = load convert_mdpdf.py placed next to .exe

MEDIA_RES_OPTIONS: list[tuple[str, str]] = [
    ("Low", "MEDIA_RESOLUTION_LOW"),
    ("Medium", "MEDIA_RESOLUTION_MEDIUM"),
    ("High", "MEDIA_RESOLUTION_HIGH"),
]


def app_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


BASE_DIR = app_base_dir()
BOOKS_DIR = BASE_DIR / "books"
OUTPUT_DIR = BASE_DIR / "output"
RUNS_DIR = BASE_DIR / "runs"
PROMPT_FILE = BASE_DIR / "prompt.txt"
EXTERNAL_FUSER_EXE = BASE_DIR / "PDF Fuser.exe"
EXTERNAL_CONVERTER_PY = BASE_DIR / "convert_mdpdf.py"


def ensure_workspace_dirs() -> None:
    BOOKS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    if not PROMPT_FILE.exists():
        PROMPT_FILE.write_text(DEFAULT_PROMPT, encoding="utf-8")


def human_size(num_bytes: int) -> str:
    value = float(max(0, num_bytes))
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024.0 or unit == "GB":
            return f"{value:.0f} {unit}" if unit in ("B", "KB") else f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{num_bytes} B"


def inspect_pdf(path: Path) -> tuple[int, int, bool, bool]:
    """Return (pages, size_bytes, is_encrypted, read_error)."""
    try:
        size_bytes = path.stat().st_size
    except OSError:
        return -1, 0, False, True

    try:
        with open(path, "rb") as fh:
            reader = PdfReader(fh)
            if reader.is_encrypted:
                return -1, size_bytes, True, False
            return len(reader.pages), size_bytes, False, False
    except Exception:
        return -1, size_bytes, False, True


def load_md_to_pdf_converter() -> Callable[..., Path] | None:
    """Resolve convert_mdpdf.convert_md_to_pdf from disk (if allowed) or bundled imports."""
    if ALLOW_EXTERNAL_CONVERTER and EXTERNAL_CONVERTER_PY.is_file():
        spec = importlib.util.spec_from_file_location(
            "external_convert_mdpdf", str(EXTERNAL_CONVERTER_PY)
        )
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            fn = getattr(module, "convert_md_to_pdf", None)
            return fn if callable(fn) else None

    try:
        module = importlib.import_module("convert_mdpdf")
        fn = getattr(module, "convert_md_to_pdf", None)
        return fn if callable(fn) else None
    except ImportError:
        return None


# ---------------------------------------------------------------------------
# Ephemeral In-Memory Secret Storage
# ---------------------------------------------------------------------------


class SecretKeyBuffer:
    """Holds the API key strictly in a mutable bytearray and zeroes it on wipe."""

    def __init__(self) -> None:
        self._buf = bytearray()

    def set(self, raw_key: str) -> None:
        self.clear()
        cleaned = raw_key.strip().strip('"').strip("'")
        if not cleaned:
            raise ValueError("Please enter your Gemini API key.")
        if "\n" in cleaned or "\r" in cleaned or " " in cleaned:
            raise ValueError("API key cannot contain spaces or line breaks.")
        if cleaned.upper() == "YOUR_GEMINI_API_KEY" or len(cleaned) < 16:
            raise ValueError("That doesn't look like a valid Gemini API key.")
        self._buf = bytearray(cleaned.encode("utf-8"))

    def has_key(self) -> bool:
        return len(self._buf) > 0

    def reveal_once(self) -> str:
        if not self._buf:
            raise ValueError("No API key loaded in memory.")
        return bytes(self._buf).decode("utf-8")

    def matches(self, candidate: str) -> bool:
        if not self._buf or not candidate:
            return False
        raw = candidate.strip().strip('"').strip("'").encode("utf-8")
        if len(raw) != len(self._buf):
            return False
        diff = 0
        for a, b in zip(self._buf, raw):
            diff |= a ^ b
        return diff == 0

    def clear(self) -> None:
        for i in range(len(self._buf)):
            self._buf[i] = 0
        del self._buf[:]
        gc.collect()

    def __repr__(self) -> str:
        return "<SecretKeyBuffer [REDACTED]>"

    __str__ = __repr__


# ---------------------------------------------------------------------------
# Procedural Vector Iconography (2× supersampled)
# ---------------------------------------------------------------------------


def _new_canvas(size: int) -> tuple[QPixmap, QPainter]:
    pix = QPixmap(size * 2, size * 2)
    pix.setDevicePixelRatio(2.0)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    return pix, p


def make_app_icon(size: int = 32) -> QIcon:
    pix, p = _new_canvas(size)
    s = size / 32.0
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#3B82F6"))
    grad.setColorAt(1.0, QColor("#1D4ED8"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(grad)
    p.drawRoundedRect(QRectF(1 * s, 1 * s, 30 * s, 30 * s), 8 * s, 8 * s)

    p.setBrush(QColor(255, 255, 255, 165))
    p.drawRoundedRect(QRectF(7.5 * s, 6.5 * s, 11.5 * s, 15 * s), 2.5 * s, 2.5 * s)
    p.setBrush(QColor("#FFFFFF"))
    p.drawRoundedRect(QRectF(13 * s, 10.5 * s, 11.5 * s, 15 * s), 2.5 * s, 2.5 * s)

    pen = QPen(QColor("#2563EB"), 1.9 * s, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawLine(QPointF(16 * s, 15.8 * s), QPointF(21.5 * s, 15.8 * s))
    p.drawLine(QPointF(16 * s, 19.6 * s), QPointF(19.8 * s, 19.6 * s))
    p.end()
    return QIcon(pix)


def make_shield_lock_hero_pixmap() -> QPixmap:
    pix, p = _new_canvas(76)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#DBEAFE"))
    p.drawEllipse(QRectF(4, 4, 68, 68))
    p.setBrush(QColor("#EFF6FF"))
    p.drawEllipse(QRectF(12, 12, 52, 52))

    shield = QPainterPath()
    shield.moveTo(38, 19)
    shield.lineTo(52, 24.5)
    shield.lineTo(52, 37.5)
    shield.cubicTo(52, 47.5, 45.2, 53.5, 38, 57)
    shield.cubicTo(30.8, 53.5, 24, 47.5, 24, 37.5)
    shield.lineTo(24, 24.5)
    shield.closeSubpath()

    p.setPen(QPen(QColor("#2563EB"), 2.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(QColor("#FFFFFF"))
    p.drawPath(shield)

    p.setPen(QPen(QColor("#2563EB"), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(33.5, 29.5, 9, 10), 0 * 16, 180 * 16)
    p.setBrush(QColor("#EFF6FF"))
    p.drawRoundedRect(QRectF(31.5, 35.5, 13, 10.5), 2.5, 2.5)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#2563EB"))
    p.drawEllipse(QRectF(36.7, 39.2, 2.6, 2.6))
    p.end()
    return pix


def make_minimize_icon(color: str = "#475569") -> QIcon:
    pix, p = _new_canvas(16)
    p.setPen(QPen(QColor(color), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(4, 11), QPointF(12, 11))
    p.end()
    return QIcon(pix)


def make_close_icon(color: str = "#475569") -> QIcon:
    pix, p = _new_canvas(16)
    p.setPen(QPen(QColor(color), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(4, 4), QPointF(12, 12))
    p.drawLine(QPointF(12, 4), QPointF(4, 12))
    p.end()
    return QIcon(pix)


def make_lock_icon(color: str = "#475569") -> QIcon:
    pix, p = _new_canvas(16)
    p.setPen(QPen(QColor(color), 1.45, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(5, 2.2, 6, 6.2), 0 * 16, 180 * 16)
    p.drawRoundedRect(QRectF(3.5, 6.2, 9, 7.2), 1.8, 1.8)
    p.end()
    return QIcon(pix)


def make_key_icon(color: str = "#64748B") -> QIcon:
    pix, p = _new_canvas(18)
    p.setPen(QPen(QColor(color), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QRectF(2.5, 5.5, 6.8, 6.8))
    p.drawLine(QPointF(9.3, 8.9), QPointF(15.5, 8.9))
    p.drawLine(QPointF(13.0, 8.9), QPointF(13.0, 11.7))
    p.drawLine(QPointF(15.2, 8.9), QPointF(15.2, 11.2))
    p.end()
    return QIcon(pix)


def make_eye_icon(visible: bool, color: str = "#64748B") -> QIcon:
    pix, p = _new_canvas(18)
    p.setPen(QPen(QColor(color), 1.55, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    eye = QPainterPath()
    eye.moveTo(2.0, 9.0)
    eye.cubicTo(4.8, 4.2, 13.2, 4.2, 16.0, 9.0)
    eye.cubicTo(13.2, 13.8, 4.8, 13.8, 2.0, 9.0)
    p.drawPath(eye)
    p.drawEllipse(QRectF(6.8, 6.8, 4.4, 4.4))
    if not visible:
        p.drawLine(QPointF(3.5, 14.5), QPointF(14.5, 3.5))
    p.end()
    return QIcon(pix)


def make_output_icon(color: str = "#2563EB") -> QIcon:
    pix, p = _new_canvas(20)
    p.setPen(QPen(QColor(color), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawLine(QPointF(10, 3), QPointF(10, 12))
    p.drawLine(QPointF(6.2, 8.8), QPointF(10, 12.6))
    p.drawLine(QPointF(13.8, 8.8), QPointF(10, 12.6))
    tray = QPainterPath()
    tray.moveTo(4, 13.5)
    tray.lineTo(4, 15.8)
    tray.quadTo(4, 17, 5.2, 17)
    tray.lineTo(14.8, 17)
    tray.quadTo(16, 17, 16, 15.8)
    tray.lineTo(16, 13.5)
    p.drawPath(tray)
    p.end()
    return QIcon(pix)


def make_merge_icon(color: str = "#334155") -> QIcon:
    pix, p = _new_canvas(18)
    p.setPen(QPen(QColor(color), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    left = QPainterPath()
    left.moveTo(3, 4.5)
    left.cubicTo(7.5, 4.5, 7.5, 9, 11.5, 9)
    left.lineTo(15, 9)
    p.drawPath(left)
    right = QPainterPath()
    right.moveTo(3, 13.5)
    right.cubicTo(7.5, 13.5, 7.5, 9, 11.5, 9)
    p.drawPath(right)
    p.drawLine(QPointF(12.2, 6.2), QPointF(15.2, 9))
    p.drawLine(QPointF(12.2, 11.8), QPointF(15.2, 9))
    p.end()
    return QIcon(pix)


def make_play_icon(color: str = "#FFFFFF") -> QIcon:
    pix, p = _new_canvas(16)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    tri = QPainterPath()
    tri.moveTo(4.2, 2.8)
    tri.lineTo(13.2, 8.0)
    tri.lineTo(4.2, 13.2)
    tri.closeSubpath()
    p.drawPath(tri)
    p.end()
    return QIcon(pix)


def make_stop_icon(color: str = "#DC2626") -> QIcon:
    pix, p = _new_canvas(16)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(3.5, 3.5, 9, 9), 2, 2)
    p.end()
    return QIcon(pix)


def make_check_icon(color: str = "#059669") -> QIcon:
    pix, p = _new_canvas(18)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(QRectF(1.5, 1.5, 15, 15))
    p.setPen(QPen(QColor("#FFFFFF"), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawLine(QPointF(5.4, 9.2), QPointF(8.0, 11.8))
    p.drawLine(QPointF(8.0, 11.8), QPointF(12.8, 6.4))
    p.end()
    return QIcon(pix)


def make_warn_icon(color: str = "#B45309") -> QIcon:
    pix, p = _new_canvas(18)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(QRectF(1.5, 1.5, 15, 15))
    p.setPen(QPen(QColor("#FFFFFF"), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(9, 5.2), QPointF(9, 9.6))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#FFFFFF"))
    p.drawEllipse(QRectF(8.0, 11.6, 2.0, 2.0))
    p.end()
    return QIcon(pix)


def make_alert_icon(color: str = "#DC2626") -> QIcon:
    return make_warn_icon(color)


# ---------------------------------------------------------------------------
# Shared Frameless Title Bar & Inline Status Banner
# ---------------------------------------------------------------------------


class TitleBar(QFrame):
    lock_requested = Signal()
    mode_changed = Signal(str)

    def __init__(
        self,
        window: QWidget,
        app_name: str,
        icon: QIcon,
        *,
        initial_pill: str = "Ready",
        show_lock_btn: bool = False,
        show_mode_toggle: bool = False,
    ):
        super().__init__(window)
        self.setObjectName("titleBar")
        self._window = window
        self._drag_pos: QPoint | None = None
        self.setFixedHeight(52)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 12, 0)
        layout.setSpacing(10)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(icon.pixmap(28, 28))
        icon_lbl.setFixedSize(28, 28)
        layout.addWidget(icon_lbl)

        title_lbl = QLabel(app_name)
        title_lbl.setObjectName("titleLabel")
        layout.addWidget(title_lbl)

        self.pill = QLabel(initial_pill)
        self.pill.setObjectName("headerPill")
        self.pill.setProperty("active", False)
        layout.addWidget(self.pill)

        layout.addStretch(1)

        self._legacy_btn: QPushButton | None = None
        self._v2_btn: QPushButton | None = None
        if show_mode_toggle:
            sw = QFrame()
            sw.setObjectName("modeSwitchFrame")
            sw.setFixedHeight(28)
            sw.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            swl = QHBoxLayout(sw)
            swl.setContentsMargins(2, 2, 2, 2)
            swl.setSpacing(2)

            self._legacy_btn = QPushButton("Legacy")
            self._legacy_btn.setObjectName("modeSegBtn")
            self._legacy_btn.setProperty("selected", True)
            self._legacy_btn.setFixedHeight(22)
            self._legacy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self._legacy_btn.clicked.connect(lambda: self._emit_mode("legacy"))

            self._v2_btn = QPushButton("Engine v2")
            self._v2_btn.setObjectName("modeSegBtn")
            self._v2_btn.setProperty("selected", False)
            self._v2_btn.setFixedHeight(22)
            self._v2_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self._v2_btn.clicked.connect(lambda: self._emit_mode("v2"))

            swl.addWidget(self._legacy_btn)
            swl.addWidget(self._v2_btn)
            layout.addWidget(sw, 0, Qt.AlignmentFlag.AlignVCenter)

        if show_lock_btn:
            lock_btn = QPushButton("  Lock Key")
            lock_btn.setObjectName("lockKeyBtn")
            lock_btn.setIcon(make_lock_icon("#475569"))
            lock_btn.setIconSize(QSize(13, 13))
            lock_btn.setFixedHeight(28)
            lock_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            lock_btn.setToolTip("Wipe the API key from memory and lock the workspace")
            lock_btn.clicked.connect(self.lock_requested.emit)
            layout.addWidget(lock_btn)

        min_btn = QPushButton()
        min_btn.setObjectName("winCtrlBtn")
        min_btn.setIcon(make_minimize_icon("#475569"))
        min_btn.setIconSize(QSize(14, 14))
        min_btn.setFixedSize(32, 32)
        min_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        min_btn.setToolTip("Minimize")
        min_btn.clicked.connect(self._window.showMinimized)
        layout.addWidget(min_btn)

        self._close_btn = QPushButton()
        self._close_btn.setObjectName("winCloseBtn")
        self._close_normal = make_close_icon("#475569")
        self._close_hover = make_close_icon("#DC2626")
        self._close_btn.setIcon(self._close_normal)
        self._close_btn.setIconSize(QSize(14, 14))
        self._close_btn.setFixedSize(32, 32)
        self._close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close_btn.setToolTip("Close")
        self._close_btn.installEventFilter(self)
        self._close_btn.clicked.connect(self._window.close)
        layout.addWidget(self._close_btn)

    def _emit_mode(self, mode: str) -> None:
        self.set_mode(mode)
        self.mode_changed.emit(mode)

    def set_mode(self, mode: str) -> None:
        if self._legacy_btn is None or self._v2_btn is None:
            return
        for btn, active in ((self._legacy_btn, mode == "legacy"), (self._v2_btn, mode == "v2")):
            btn.setProperty("selected", active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def set_mode_enabled(self, enabled: bool) -> None:
        if self._legacy_btn is not None:
            self._legacy_btn.setEnabled(enabled)
        if self._v2_btn is not None:
            self._v2_btn.setEnabled(enabled)

    def set_pill(self, text: str, active: bool) -> None:
        self.pill.setText(text)
        self.pill.setProperty("active", active)
        self.pill.style().unpolish(self.pill)
        self.pill.style().polish(self.pill)

    def eventFilter(self, obj, event) -> bool:
        if obj is self._close_btn:
            if event.type() == QEvent.Type.Enter:
                self._close_btn.setIcon(self._close_hover)
            elif event.type() == QEvent.Type.Leave:
                self._close_btn.setIcon(self._close_normal)
        return super().eventFilter(obj, event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self._window.windowHandle()
            if handle is not None and handle.startSystemMove():
                event.accept()
                return
            self._drag_pos = event.globalPosition().toPoint() - self._window.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._window.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_pos = None
        event.accept()

class CleanComboBox(QComboBox):
    """QComboBox with a minimal chevron and full-box focus ring (including editable mode)."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedHeight(28)

    def setEditable(self, editable: bool) -> None:
        super().setEditable(editable)
        if editable and self.lineEdit() is not None:
            self.lineEdit().installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj is self.lineEdit() and event.type() in (
            QEvent.Type.FocusIn,
            QEvent.Type.FocusOut,
        ):
            self.setProperty("focused", event.type() == QEvent.Type.FocusIn)
            self.style().unpolish(self)
            self.style().polish(self)
            self.update()
        return super().eventFilter(obj, event)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx = self.width() - 14.0
        cy = self.height() / 2.0
        if not self.isEnabled():
            color = QColor("#CBD5E1")
        elif self.property("focused"):
            color = QColor("#2563EB")
        else:
            color = QColor("#64748B")
        p.setPen(
            QPen(
                color,
                1.5,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
        )
        p.drawLine(QPointF(cx - 4.2, cy - 2.1), QPointF(cx, cy + 2.1))
        p.drawLine(QPointF(cx, cy + 2.1), QPointF(cx + 4.2, cy - 2.1))
        p.end()


class CleanCheckBox(QCheckBox):
    """QCheckBox with a painted white checkmark inside a rounded blue box."""

    def __init__(self, text: str = "", parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setFixedHeight(22)

    def sizeHint(self) -> QSize:
        fm = self.fontMetrics()
        return QSize(16 + 10 + fm.horizontalAdvance(self.text()) + 4, max(22, fm.height() + 4))

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        box = 16.0
        rect = QRectF(1.0, (self.height() - box) / 2.0, box, box)

        if self.isChecked():
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#2563EB"))
            p.drawRoundedRect(rect, 4.0, 4.0)
            p.setPen(
                QPen(
                    QColor("#FFFFFF"),
                    2.0,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                    Qt.PenJoinStyle.RoundJoin,
                )
            )
            p.drawLine(
                QPointF(rect.left() + 3.9, rect.top() + 8.3),
                QPointF(rect.left() + 6.9, rect.top() + 11.3),
            )
            p.drawLine(
                QPointF(rect.left() + 6.9, rect.top() + 11.3),
                QPointF(rect.left() + 12.1, rect.top() + 5.1),
            )
        else:
            p.setPen(QPen(QColor("#CBD5E1"), 1.2))
            p.setBrush(QColor("#FFFFFF"))
            p.drawRoundedRect(rect, 4.0, 4.0)

        p.setPen(QColor("#1E293B") if self.isEnabled() else QColor("#94A3B8"))
        p.setFont(self.font())
        text_rect = QRectF(box + 9.0, 0.0, self.width() - box - 9.0, self.height())
        p.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
        p.end()


class StatusBanner(QFrame):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("statusBanner")
        self.setProperty("kind", "success")
        self.setFixedHeight(40)
        sp = self.sizePolicy()
        sp.setRetainSizeWhenHidden(True)
        self.setSizePolicy(sp)
        self.setVisible(False)
        self._target_path: Path | None = None
        self._detail_text = ""

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 8, 0)
        layout.setSpacing(8)


        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(18, 18)
        layout.addWidget(self.icon_lbl)

        self.msg_lbl = QLabel()
        self.msg_lbl.setObjectName("bannerText")
        self.msg_lbl.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        layout.addWidget(self.msg_lbl, 1)

        self.folder_btn = QPushButton("Folder")
        self.folder_btn.setObjectName("bannerActionBtn")
        self.folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.folder_btn.clicked.connect(self._open_folder)
        layout.addWidget(self.folder_btn)

        self.details_btn = QPushButton("Details")
        self.details_btn.setObjectName("bannerActionBtn")
        self.details_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.details_btn.clicked.connect(self._show_details)
        layout.addWidget(self.details_btn)

        dismiss_btn = QPushButton("×")
        dismiss_btn.setObjectName("bannerDismissBtn")
        dismiss_btn.setFixedSize(22, 22)
        dismiss_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        dismiss_btn.clicked.connect(lambda: self.setVisible(False))
        layout.addWidget(dismiss_btn)

    def _set_kind(self, kind: str) -> None:
        self.setProperty("kind", kind)
        self.style().unpolish(self)
        self.style().polish(self)

    def show_message(
        self, kind: str, short_text: str, detail: str = "", target: Path | None = None
    ) -> None:
        self._set_kind(kind)
        self._target_path = target
        self._detail_text = detail or short_text
        if kind == "success":
            self.icon_lbl.setPixmap(make_check_icon("#059669").pixmap(18, 18))
        elif kind == "warning":
            self.icon_lbl.setPixmap(make_warn_icon("#B45309").pixmap(18, 18))
        else:
            self.icon_lbl.setPixmap(make_alert_icon("#DC2626").pixmap(18, 18))

        self.msg_lbl.setText(short_text)
        self.msg_lbl.setToolTip(self._detail_text)
        self.folder_btn.setVisible(target is not None)
        self.details_btn.setVisible(bool(detail))
        self.setVisible(True)

    def _open_folder(self) -> None:
        if self._target_path is not None:
            folder = self._target_path if self._target_path.is_dir() else self._target_path.parent
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def _show_details(self) -> None:
        QMessageBox.information(self.window(), "Studio — Details", self._detail_text)


# ---------------------------------------------------------------------------
# Smooth Custom-Painted Single-Book PDF Drop Zone
# ---------------------------------------------------------------------------


class BookDropZone(QWidget):
    pdf_selected = Signal(Path)
    cleared = Signal()
    select_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setFixedHeight(82)
        self._dragging = False
        self._hovered = False
        self._pdf_path: Path | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 8, 12, 8)

        self.stack = QStackedWidget()
        outer.addWidget(self.stack)

        empty = QWidget()
        empty.setCursor(Qt.CursorShape.PointingHandCursor)
        el = QVBoxLayout(empty)
        el.setContentsMargins(8, 2, 8, 2)
        el.setSpacing(6)
        el.addStretch(1)

        title = QLabel("Drop book.pdf here")
        title.setObjectName("dropTitleSmall")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        el.addWidget(title)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        pick_btn = QPushButton("Select PDF  +")
        pick_btn.setObjectName("selectPillBtn")
        pick_btn.setFixedHeight(30)
        pick_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        pick_btn.clicked.connect(self.select_requested.emit)
        btn_row.addWidget(pick_btn)
        btn_row.addStretch()
        el.addLayout(btn_row)
        el.addStretch(1)
        self.stack.addWidget(empty)

        card_wrap = QWidget()
        cl = QHBoxLayout(card_wrap)
        cl.setContentsMargins(0, 0, 0, 0)

        self.card = QFrame()
        self.card.setObjectName("bookCard")
        self.card.setFixedHeight(56)
        card_layout = QHBoxLayout(self.card)
        card_layout.setContentsMargins(12, 8, 10, 8)
        card_layout.setSpacing(10)

        self.badge = QLabel("PDF")
        self.badge.setObjectName("pdfBadge")
        self.badge.setProperty("state", "ok")
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.badge.setFixedSize(28, 34)
        card_layout.addWidget(self.badge)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self.name_lbl = QLabel()
        self.name_lbl.setObjectName("bookCardTitle")
        self.meta_lbl = QLabel()
        self.meta_lbl.setObjectName("bookCardMeta")
        text_col.addWidget(self.name_lbl)
        text_col.addWidget(self.meta_lbl)
        card_layout.addLayout(text_col, 1)

        rem_btn = QPushButton("×")
        rem_btn.setObjectName("cardRemoveBtn")
        rem_btn.setFixedSize(26, 26)
        rem_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        rem_btn.setToolTip("Clear selected PDF")
        rem_btn.clicked.connect(self.clear)
        card_layout.addWidget(rem_btn)

        cl.addWidget(self.card)
        self.stack.addWidget(card_wrap)

    def set_pdf(
        self, path: Path, pages: int, size_bytes: int, encrypted: bool, error: bool
    ) -> None:
        self._pdf_path = path
        elided = QFontMetrics(self.name_lbl.font()).elidedText(
            path.name, Qt.TextElideMode.ElideMiddle, 230
        )
        self.name_lbl.setText(elided)
        self.name_lbl.setToolTip(str(path))

        if encrypted:
            self.badge.setText("LCK")
            self.badge.setProperty("state", "warn")
            self.meta_lbl.setText(f"Encrypted  •  {human_size(size_bytes)}")
        elif error:
            self.badge.setText("ERR")
            self.badge.setProperty("state", "err")
            self.meta_lbl.setText("Unreadable PDF")
        else:
            self.badge.setText("PDF")
            self.badge.setProperty("state", "ok")
            page_word = "page" if pages == 1 else "pages"
            self.meta_lbl.setText(f"{pages} {page_word}  •  {human_size(size_bytes)}")

        self.badge.style().unpolish(self.badge)
        self.badge.style().polish(self.badge)
        self.stack.setCurrentIndex(1)
        self.update()

    def clear(self) -> None:
        self._pdf_path = None
        self.stack.setCurrentIndex(0)
        self.update()
        self.cleared.emit()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        populated = self._pdf_path is not None

        if self._dragging:
            fill, stroke, width = QColor("#E0EEFF"), QColor("#2563EB"), 2.2
        elif self._hovered and not populated:
            fill, stroke, width = QColor("#EFF6FF"), QColor("#2563EB"), 2.0
        elif populated:
            fill, stroke, width = QColor("#F8FAFC"), QColor("#93C5FD"), 1.6
        else:
            fill, stroke, width = QColor("#F8FBFF"), QColor("#60A5FA"), 1.9

        pen = QPen(stroke, width, Qt.PenStyle.CustomDashLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        pen.setDashPattern([7, 5])
        p.setBrush(fill)
        p.setPen(pen)
        p.drawRoundedRect(rect, 20, 20)
        p.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.stack.currentIndex() == 0:
            self.select_requested.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def enterEvent(self, event) -> None:
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._dragging = True
            self.update()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self._dragging = False
        self.update()
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self._dragging = False
        self.update()
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    candidate = Path(url.toLocalFile())
                    if candidate.is_file() and candidate.suffix.lower() == ".pdf":
                        self.pdf_selected.emit(candidate)
                        event.acceptProposedAction()
                        return
        event.ignore()


# ---------------------------------------------------------------------------
# API Usage & Incremental State Card
# ---------------------------------------------------------------------------


class UsageTelemetryCard(QFrame):
    reset_pages_requested = Signal()
    clear_ledger_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("settingsCard")
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(6)

        hdr = QHBoxLayout()
        hdr.setSpacing(6)
        title = QLabel("API USAGE & STATE")
        title.setObjectName("sectionCaption")
        hdr.addWidget(title)

        self.page_pill = QLabel("Fresh")
        self.page_pill.setObjectName("stateBadge")
        self.page_pill.setProperty("state", "idle")
        hdr.addWidget(self.page_pill)
        hdr.addStretch(1)

        self.reset_pages_btn = QPushButton("Reset Pages")
        self.reset_pages_btn.setObjectName("miniOutlineBtn")
        self.reset_pages_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_pages_btn.setToolTip(
            "Sets last_processed_page to 0 while keeping cumulative API usage totals"
        )
        self.reset_pages_btn.clicked.connect(self.reset_pages_requested.emit)
        hdr.addWidget(self.reset_pages_btn)

        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setObjectName("miniOutlineBtn")
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setToolTip("Resets both page progress and cumulative token ledger")
        self.clear_btn.clicked.connect(self.clear_ledger_requested.emit)
        hdr.addWidget(self.clear_btn)

        layout.addLayout(hdr)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(4)

        self._val_labels: dict[str, QLabel] = {}
        metrics = [
            (0, 0, "requests", "Requests", "0", False),
            (0, 1, "input", "Input Tok", "0", False),
            (0, 2, "output", "Output Tok", "0", False),
            (1, 0, "thinking", "Thinking", "0", False),
            (1, 1, "last_chunk", "Last Chunk", "—", False),
            (1, 2, "cost", "Est. Cost", "$0.000000", True),
        ]
        for row, col, key, caption, initial, accent in metrics:
            cell = QVBoxLayout()
            cell.setSpacing(1)
            cap_lbl = QLabel(caption)
            cap_lbl.setObjectName("metricLabel")
            val_lbl = QLabel(initial)
            val_lbl.setObjectName("metricValueAccent" if accent else "metricValue")
            cell.addWidget(cap_lbl)
            cell.addWidget(val_lbl)
            grid.addLayout(cell, row, col)
            self._val_labels[key] = val_lbl

        layout.addLayout(grid)

    def set_controls_enabled(self, enabled: bool) -> None:
        self.reset_pages_btn.setEnabled(enabled)
        self.clear_btn.setEnabled(enabled)

    def set_ledger_tooltip(self, progress_path: Path | None) -> None:
        if progress_path is None:
            self.setToolTip("")
        else:
            self.setToolTip(f"State & usage ledger: {progress_path}")

    def update_view(
        self,
        state: dict[str, Any],
        total_pages: int = 0,
        *,
        last_chunk_telemetry: dict[str, Any] | None = None,
        free_tier_rates: bool = False,
        pill_override: tuple[str, str] | None = None,
    ) -> None:
        last_p = int(state.get("last_processed_page", 0))
        u = state.get("api_usage", {})

        if pill_override is not None:
            pill_text, pill_state = pill_override
        elif total_pages <= 0:
            pill_text, pill_state = "Fresh", "idle"
        elif last_p == 0:
            pill_text, pill_state = f"0 / {total_pages}", "idle"
        elif last_p < total_pages:
            pill_text, pill_state = f"p. {last_p} / {total_pages}", "active"
        elif last_p == total_pages:
            pill_text, pill_state = "Complete", "done"
        else:
            pill_text, pill_state = f"p. {last_p} > {total_pages}", "warn"

        self.page_pill.setText(pill_text)
        self.page_pill.setProperty("state", pill_state)
        self.page_pill.style().unpolish(self.page_pill)
        self.page_pill.style().polish(self.page_pill)

        self._val_labels["requests"].setText(f"{int(u.get('total_requests', 0)):,}")
        self._val_labels["input"].setText(f"{int(u.get('total_input_tokens', 0)):,}")
        self._val_labels["output"].setText(f"{int(u.get('total_output_tokens', 0)):,}")
        self._val_labels["thinking"].setText(f"{int(u.get('total_thinking_tokens', 0)):,}")

        cost_val = float(u.get("estimated_cost_usd", 0.0))
        if free_tier_rates and cost_val == 0.0:
            self._val_labels["cost"].setText("Free tier")
        else:
            self._val_labels["cost"].setText(f"${cost_val:.6f}")

        if last_chunk_telemetry is None:
            self._val_labels["last_chunk"].setText("—")
        elif last_chunk_telemetry.get("free_tier_mode"):
            total_c_tok = (
                int(last_chunk_telemetry["chunk_input_tokens"])
                + int(last_chunk_telemetry["chunk_output_tokens"])
                + int(last_chunk_telemetry["chunk_thinking_tokens"])
            )
            self._val_labels["last_chunk"].setText(f"+{total_c_tok:,} tok")
        else:
            self._val_labels["last_chunk"].setText(
                f"+${float(last_chunk_telemetry['chunk_cost_usd']):.6f}"
            )


# ---------------------------------------------------------------------------
# Embedded PDF Fuser Subclass (Reuses pdf_fuser.py Unchanged)
# ---------------------------------------------------------------------------

if PdfFuserWindow is not None:

    class EmbeddedFuserWindow(PdfFuserWindow):
        fused_ready = Signal(str)

        def __init__(self, output_dir: Path):
            super().__init__()
            self._last_fused: str | None = None
            self.setWindowModality(Qt.WindowModality.ApplicationModal)
            self.output_edit.setText(str(output_dir))

            self.use_book_btn = QPushButton("Use & Close")
            self.use_book_btn.setObjectName("bannerActionBtn")
            self.use_book_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.use_book_btn.setVisible(False)
            self.use_book_btn.clicked.connect(self._use_and_close)
            self.banner.layout().insertWidget(2, self.use_book_btn)

        def _on_fuse_success(
            self, output_path: str, file_count: int, total_pages: int
        ) -> None:
            self._last_fused = output_path
            super()._on_fuse_success(output_path, file_count, total_pages)
            self.use_book_btn.setVisible(True)
            self.fused_ready.emit(output_path)

        def _use_and_close(self) -> None:
            if self._last_fused:
                self.fused_ready.emit(self._last_fused)
            self.close()

        def closeEvent(self, event: QCloseEvent) -> None:
            if getattr(self, "_worker", None) is not None and self._worker.isRunning():
                QMessageBox.information(
                    self,
                    "PDF Fuser",
                    "Merging is still in progress. Please wait a moment for it to finish.",
                )
                event.ignore()
                return
            event.accept()

else:
    EmbeddedFuserWindow = None


# ---------------------------------------------------------------------------
# Background Processing Worker
# ---------------------------------------------------------------------------


class StudyGuideWorker(QThread):
    progress = Signal(int, int, int, int, int, str)
    telemetry_updated = Signal(dict)
    # (result_path, md_path, total_pages, converted_to_pdf, skipped, notice_msg)
    finished_ok = Signal(str, str, int, bool, bool, str)
    cancelled = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        secret_buf: SecretKeyBuffer,
        pdf_path: Path,
        prompt_text: str,
        output_md_path: Path,
        output_pdf_path: Path,
        progress_path: Path,
        pages_per_chunk: int,
        delay_seconds: float,
        test_first_chunk_only: bool,
        model_name: str,
        input_cost_per_1m: float,
        output_cost_per_1m: float,
        thinking_level: str | None = DEFAULT_THINKING_LEVEL,
        media_resolution: str = DEFAULT_MEDIA_RESOLUTION,
    ):
        super().__init__()
        self._secret_buf = secret_buf
        self._pdf_path = pdf_path
        self._prompt_text = prompt_text
        self._output_md_path = output_md_path
        self._output_pdf_path = output_pdf_path
        self._progress_path = progress_path
        self._pages_per_chunk = pages_per_chunk
        self._delay_seconds = delay_seconds
        self._test_first_chunk_only = test_first_chunk_only
        self._model_name = model_name
        self._input_cost_per_1m = input_cost_per_1m
        self._output_cost_per_1m = output_cost_per_1m
        self._thinking_level = thinking_level
        self._media_resolution = media_resolution
        self._cancel_event = threading.Event()


    def request_cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        api_key = ""
        try:
            api_key = self._secret_buf.reveal_once()
            last_pages = (0, 0, 0, 0)

            def _on_book_progress(
                done: int, total: int, c_idx: int, c_total: int, msg: str
            ) -> None:
                nonlocal last_pages
                last_pages = (done, total, c_idx, c_total)
                pct = int((done / total) * 90) if total > 0 else 0
                self.progress.emit(min(90, pct), done, total, c_idx, c_total, msg)

            result = process_book(
                api_key=api_key,
                pdf_path=self._pdf_path,
                prompt_text=self._prompt_text,
                output_md_path=self._output_md_path,
                progress_path=self._progress_path,
                pages_per_chunk=self._pages_per_chunk,
                delay_seconds=self._delay_seconds,
                test_first_chunk_only=self._test_first_chunk_only,
                model_name=self._model_name,
                thinking_level=self._thinking_level,
                media_resolution=self._media_resolution,
                input_cost_per_1m=self._input_cost_per_1m,
                output_cost_per_1m=self._output_cost_per_1m,
                progress_callback=_on_book_progress,
                telemetry_callback=lambda t: self.telemetry_updated.emit(t),
                cancel_event=self._cancel_event,
            )

            # Wipe transient string reference before local PDF conversion
            api_key = ""

            if self._cancel_event.is_set():
                self.cancelled.emit(str(result.md_path))
                return

            # If skipped (already 100% processed), skip Gemini calls completely;
            # still attempt PDF conversion only if the PDF doesn't exist yet.
            if result.skipped:
                if self._output_pdf_path.is_file():
                    self.progress.emit(
                        100,
                        result.total_book_pages,
                        result.total_book_pages,
                        0,
                        0,
                        f"Already complete ({result.total_book_pages}/{result.total_book_pages} pages) — 0 tokens spent",
                    )
                    self.finished_ok.emit(
                        str(self._output_pdf_path),
                        str(result.md_path),
                        result.total_book_pages,
                        True,
                        True,
                        "",
                    )
                    return

                converter = load_md_to_pdf_converter() if result.md_path.is_file() else None
                if converter is not None:
                    try:
                        pdf_res = converter(result.md_path, self._output_pdf_path)
                        final_pdf = Path(pdf_res) if pdf_res else self._output_pdf_path
                        self.progress.emit(
                            100,
                            result.total_book_pages,
                            result.total_book_pages,
                            0,
                            0,
                            "Converted existing Markdown to PDF (0 tokens spent)",
                        )
                        self.finished_ok.emit(
                            str(final_pdf),
                            str(result.md_path),
                            result.total_book_pages,
                            True,
                            True,
                            "",
                        )
                        return
                    except Exception:
                        pass

                self.progress.emit(
                    100,
                    result.total_book_pages,
                    result.total_book_pages,
                    0,
                    0,
                    f"Already complete ({result.total_book_pages}/{result.total_book_pages} pages) — 0 tokens spent",
                )
                self.finished_ok.emit(
                    str(result.md_path),
                    str(result.md_path),
                    result.total_book_pages,
                    False,
                    True,
                    "All pages already accounted for in progress.json — zero API tokens spent.",
                )
                return

            done_p, total_p, c_idx, c_total = last_pages
            self.progress.emit(
                92, done_p, total_p, c_idx, c_total, "Converting Markdown to PDF..."
            )

            converter = load_md_to_pdf_converter()
            if converter is None:
                self.progress.emit(100, total_p, total_p, c_idx, c_total, "Markdown guide saved")
                self.finished_ok.emit(
                    str(result.md_path),
                    str(result.md_path),
                    result.total_book_pages,
                    False,
                    False,
                    "convert_mdpdf.py was not found — saved Markdown study guide instead.",
                )
                return

            assets_dir = BASE_DIR / "assets"
            if not (assets_dir / "mermaid" / "mermaid.min.js").is_file() or not (
                assets_dir / "katex" / "katex.min.js"
            ).is_file():
                self.progress.emit(
                    92,
                    done_p,
                    total_p,
                    c_idx,
                    c_total,
                    "Local assets missing — using CDN (run --download-assets for offline use)",
                )

            try:
                pdf_result = converter(
                    result.md_path,
                    self._output_pdf_path,
                    progress_callback=lambda m: self.progress.emit(
                        95, done_p, total_p, c_idx, c_total, str(m)
                    ),
                )
                final_pdf = Path(pdf_result) if pdf_result else self._output_pdf_path
                self.progress.emit(100, total_p, total_p, c_idx, c_total, "Study guide complete")
                self.finished_ok.emit(
                    str(final_pdf),
                    str(result.md_path),
                    result.total_book_pages,
                    True,
                    False,
                    "",
                )
            except NotImplementedError as exc:
                self.progress.emit(100, total_p, total_p, c_idx, c_total, "Markdown guide saved")
                self.finished_ok.emit(
                    str(result.md_path),
                    str(result.md_path),
                    result.total_book_pages,
                    False,
                    False,
                    str(exc),
                )
            except Exception as exc:
                self.progress.emit(
                    100, total_p, total_p, c_idx, c_total, "Markdown saved (PDF step failed)"
                )
                self.finished_ok.emit(
                    str(result.md_path),
                    str(result.md_path),
                    result.total_book_pages,
                    False,
                    False,
                    f"Markdown saved, but convert_mdpdf failed: {redact_secret(str(exc), api_key)}",
                )

        except ProcessCancelledError:
            partial = str(self._output_md_path) if self._output_md_path.is_file() else ""
            self.cancelled.emit(partial)
        except Exception as exc:
            self.failed.emit(redact_secret(str(exc), api_key))
        finally:
            api_key = ""


# ---------------------------------------------------------------------------
# Shared QSS Theme
# ---------------------------------------------------------------------------


def build_stylesheet() -> str:
    radius = "18px" if USE_TRANSLUCENT_FRAME else "0px"
    top_radius = "17px" if USE_TRANSLUCENT_FRAME else "0px"
    return f"""
        #rootFrame {{
            background-color: #FFFFFF;
            border: 1px solid #DCE4EE;
            border-radius: {radius};
        }}
        #titleBar {{
            background-color: #FFFFFF;
            border-bottom: 1px solid #EDF2F7;
            border-top-left-radius: {top_radius};
            border-top-right-radius: {top_radius};
        }}
        #titleLabel {{
            font-size: 15px;
            font-weight: 700;
            color: #0F172A;
        }}
        #headerPill {{
            background-color: #F1F5F9;
            color: #64748B;
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
        }}
        #headerPill[active="true"] {{
            background-color: #EFF6FF;
            color: #1D4ED8;
        }}
        #stateBadge {{
            border-radius: 8px;
            padding: 2px 8px;
            font-size: 10px;
            font-weight: 700;
        }}
        #stateBadge[state="idle"] {{
            background-color: #F1F5F9;
            color: #64748B;
        }}
        #stateBadge[state="active"] {{
            background-color: #EFF6FF;
            color: #1D4ED8;
        }}
        #stateBadge[state="done"] {{
            background-color: #ECFDF5;
            color: #059669;
        }}
        #stateBadge[state="warn"] {{
            background-color: #FFFBEB;
            color: #B45309;
        }}
        #lockKeyBtn {{
            background-color: #F8FAFC;
            border: 1px solid #DCE4EE;
            border-radius: 10px;
            padding: 0 10px;
            font-size: 11px;
            font-weight: 600;
            color: #475569;
        }}
        #lockKeyBtn:hover {{
            background-color: #FEF2F2;
            border-color: #FCA5A5;
            color: #DC2626;
        }}
        #winCtrlBtn, #winCloseBtn {{
            background-color: transparent;
            border: none;
            border-radius: 8px;
        }}
        #winCtrlBtn:hover {{ background-color: #F1F5F9; }}
        #winCloseBtn:hover {{ background-color: #FEE2E2; }}
        #heroTitle {{
            font-size: 18px;
            font-weight: 700;
            color: #0F172A;
        }}
        #heroSubtitle {{
            font-size: 12px;
            color: #64748B;
        }}
        #dropTitleSmall {{
            font-size: 14px;
            font-weight: 700;
            color: #0F172A;
        }}
        #sectionCaption {{
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 0.8px;
            color: #64748B;
        }}
        #microHint {{
            font-size: 11px;
            color: #64748B;
        }}
        #metricLabel {{
            font-size: 10px;
            font-weight: 500;
            color: #64748B;
        }}
        #metricValue {{
            font-size: 12px;
            font-weight: 700;
            color: #0F172A;
        }}
        #metricValueAccent {{
            font-size: 12px;
            font-weight: 700;
            color: #1D4ED8;
        }}
        #chipBtn {{
            background-color: #EFF6FF;
            border: 1px solid #BFDBFE;
            border-radius: 10px;
            padding: 3px 11px;
            color: #1D4ED8;
            font-size: 11px;
            font-weight: 600;
        }}
        #chipBtn:hover {{ background-color: #DBEAFE; }}
        #chipBtn[dirty="true"] {{
            background-color: #2563EB;
            border-color: #2563EB;
            color: #FFFFFF;
        }}
        #chipBtn:disabled, #chipBtn[dirty="true"]:disabled {{
            background-color: #F1F5F9;
            border-color: #E2E8F0;
            color: #94A3B8;
        }}
        #miniOutlineBtn {{
            background-color: #FFFFFF;
            border: 1px solid #DCE4EE;
            border-radius: 8px;
            padding: 2px 8px;
            font-size: 10px;
            font-weight: 600;
            color: #475569;
        }}
        #miniOutlineBtn:hover {{
            background-color: #F1F5F9;
            border-color: #CBD5E1;
            color: #0F172A;
        }}
        #miniOutlineBtn:disabled {{
            color: #94A3B8;
            border-color: #E2E8F0;
        }}
        #selectPillBtn {{
            background-color: #FFFFFF;
            border: 1.5px solid #BFDBFE;
            border-radius: 15px;
            padding: 0 18px;
            color: #1D4ED8;
            font-size: 12px;
            font-weight: 600;
        }}
        #selectPillBtn:hover {{
            background-color: #2563EB;
            border-color: #2563EB;
            color: #FFFFFF;
        }}
        #inputCapsule {{
            background-color: #F8FAFC;
            border: 1.5px solid #DCE4EE;
            border-radius: 12px;
        }}
        #inputCapsule[focused="true"] {{
            background-color: #FFFFFF;
            border: 1.5px solid #2563EB;
        }}
        #capsuleIconBtn {{
            background-color: transparent;
            border: none;
            border-right: 1px solid #DCE4EE;
            border-top-left-radius: 11px;
            border-bottom-left-radius: 11px;
        }}
        #capsuleIconBtn:hover {{ background-color: #EFF6FF; }}
        #capsuleRightBtn {{
            background-color: transparent;
            border: none;
            border-radius: 8px;
        }}
        #capsuleRightBtn:hover {{ background-color: #F1F5F9; }}
        #capsuleEdit {{
            background-color: transparent;
            border: none;
            padding: 0 10px;
            font-size: 13px;
            color: #0F172A;
        }}
        #promptFrame {{
            background-color: #F8FAFC;
            border: 1.5px solid #DCE4EE;
            border-radius: 12px;
        }}
        #promptFrame[focused="true"] {{
            background-color: #FFFFFF;
            border: 1.5px solid #2563EB;
        }}
        #promptFrame[locked="true"] {{
            background-color: #F1F5F9;
            border: 1.5px solid #E2E8F0;
        }}
        #promptEdit {{
            background-color: transparent;
            border: none;
            padding: 10px 12px;
            font-size: 13px;
            color: #0F172A;
        }}
        #promptEdit:read-only, #promptEdit[locked="true"] {{
            color: #64748B;
        }}
        #bookCard {{
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 11px;
        }}
        #bookCardTitle {{
            font-size: 13px;
            font-weight: 600;
            color: #0F172A;
        }}
        #bookCardMeta {{
            font-size: 11px;
            color: #64748B;
        }}
        #pdfBadge {{
            border-radius: 4px;
            font-size: 7px;
            font-weight: 700;
        }}
        #pdfBadge[state="ok"] {{
            background-color: #FEF2F2;
            border: 1px solid #FECACA;
            color: #DC2626;
        }}
        #pdfBadge[state="warn"] {{
            background-color: #FFFBEB;
            border: 1px solid #FDE68A;
            color: #B45309;
        }}
        #pdfBadge[state="err"] {{
            background-color: #FEF2F2;
            border: 1px solid #FCA5A5;
            color: #DC2626;
        }}
        #cardRemoveBtn {{
            background: transparent;
            border: none;
            border-radius: 13px;
            font-size: 16px;
            color: #94A3B8;
        }}
        #cardRemoveBtn:hover {{
            background-color: #FEE2E2;
            color: #DC2626;
        }}
        #settingsCard {{
            background-color: #F8FAFC;
            border: 1px solid #DCE4EE;
            border-radius: 12px;
        }}
        #settingLabel {{
            font-size: 12px;
            color: #334155;
        }}
        #settingLabel:disabled {{
            color: #94A3B8;
        }}
        QSpinBox, QDoubleSpinBox, QComboBox {{
            background-color: #FFFFFF;
            border: 1px solid #DCE4EE;
            border-radius: 7px;
            padding: 0px 10px;
            min-height: 28px;
            font-size: 12px;
            color: #0F172A;
        }}
        QComboBox {{
            padding: 0px 28px 0px 10px;
        }}
        QComboBox QLineEdit {{
            background: transparent;
            border: none;
            padding: 0px;
            margin: 0px;
            font-size: 12px;
            color: #0F172A;
        }}
        QSpinBox::up-button, QSpinBox::down-button,
        QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
            width: 0px;
            height: 0px;
            border: none;
        }}
        QComboBox::drop-down {{
            subcontrol-origin: border;
            subcontrol-position: top right;
            width: 28px;
            border: none;
            background: transparent;
        }}
        QComboBox::down-arrow {{
            image: none;
            width: 0px;
            height: 0px;
        }}
        QComboBox QAbstractItemView {{
            background-color: #FFFFFF;
            border: 1px solid #DCE4EE;
            border-radius: 8px;
            padding: 4px;
            outline: 0;
            selection-background-color: #EFF6FF;
            selection-color: #1D4ED8;
            font-size: 12px;
            color: #0F172A;
        }}
        QSpinBox:focus, QDoubleSpinBox:focus,
        QComboBox:focus, QComboBox[focused="true"] {{
            border: 1px solid #2563EB;
        }}
        QComboBox:disabled {{
            background-color: #F8FAFC;
            color: #94A3B8;
        }}
        QSpinBox:disabled, QDoubleSpinBox:disabled {{
            background-color: #F1F5F9;
            border-color: #E2E8F0;
            color: #94A3B8;
        }}
        QCheckBox {{
            font-size: 12px;
            color: #334155;
            spacing: 7px;
        }}
        QCheckBox::indicator {{
            width: 15px;
            height: 15px;
            border-radius: 4px;
            border: 1.5px solid #CBD5E1;
            background-color: #FFFFFF;
        }}
        QCheckBox::indicator:checked {{
            border-color: #2563EB;
            background-color: #2563EB;
        }}
        #studyProgress {{
            background-color: #DCE4EE;
            border: none;
            border-radius: 4px;
        }}
        #studyProgress::chunk {{
            background-color: #2563EB;
            border-radius: 4px;
        }}
        #secondaryBtn {{
            background-color: #FFFFFF;
            border: 1.5px solid #DCE4EE;
            border-radius: 14px;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 0.5px;
            color: #334155;
        }}
        #secondaryBtn:hover {{
            background-color: #F8FAFC;
            border-color: #CBD5E1;
            color: #0F172A;
        }}
        #secondaryBtn:disabled {{
            background-color: #F8FAFC;
            border-color: #E2E8F0;
            color: #94A3B8;
        }}
        #stopBtn {{
            background-color: #FEF2F2;
            border: 1.5px solid #FCA5A5;
            border-radius: 14px;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 0.6px;
            color: #DC2626;
        }}
        #stopBtn:hover {{ background-color: #FEE2E2; }}
        #primaryBtn {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3B82F6, stop:1 #2563EB);
            border: none;
            border-radius: 14px;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 0.7px;
            color: #FFFFFF;
        }}
        #primaryBtn:hover {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2563EB, stop:1 #1D4ED8);
        }}
        #primaryBtn:pressed {{ background: #1E40AF; }}
        #primaryBtn:disabled {{
            background: #E2E8F0;
            color: #94A3B8;
        }}
        #statusBanner {{ border-radius: 12px; }}
        #statusBanner[kind="success"] {{
            background-color: #ECFDF5;
            border: 1px solid #A7F3D0;
        }}
        #statusBanner[kind="warning"] {{
            background-color: #FFFBEB;
            border: 1px solid #FDE68A;
        }}
        #statusBanner[kind="error"] {{
            background-color: #FEF2F2;
            border: 1px solid #FECACA;
        }}
        #bannerText {{
            font-size: 12px;
            font-weight: 600;
            color: #0F172A;
        }}
        #bannerActionBtn {{
            background-color: #FFFFFF;
            border: 1px solid #D1D5DB;
            border-radius: 8px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
            color: #1E293B;
        }}
        #bannerActionBtn:hover {{
            background-color: #F8FAFC;
            border-color: #94A3B8;
        }}
        #bannerDismissBtn {{
            background: transparent;
            border: none;
            border-radius: 11px;
            font-size: 15px;
            color: #64748B;
        }}
        #bannerDismissBtn:hover {{
            background-color: rgba(15, 23, 42, 0.06);
            color: #0F172A;
        }}
        QScrollBar:vertical {{
            background: transparent;
            width: 6px;
            margin: 4px 0 4px 2px;
        }}
        QScrollBar::handle:vertical {{
            background: #CBD5E1;
            border-radius: 3px;
            min-height: 24px;
        }}
        QScrollBar::handle:vertical:hover {{ background: #94A3B8; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: transparent;
            height: 0px;
        }}
        #errorInline {{
            font-size: 11px;
            font-weight: 600;
            color: #DC2626;
        }}
        QSizeGrip {{ background: transparent; }}
        #modeSwitchFrame {{
            background-color: #F1F5F9;
            border: 1px solid #DCE4EE;
            border-radius: 10px;
        }}
        #modeSegBtn {{
            background-color: transparent;
            border: 1px solid transparent;
            border-radius: 7px;
            padding: 0 10px;
            font-size: 11px;
            font-weight: 600;
            color: #64748B;
        }}
        #modeSegBtn[selected="true"] {{
            background-color: #FFFFFF;
            border-color: #BFDBFE;
            color: #1D4ED8;
        }}
        #modeSegBtn:disabled {{
            color: #94A3B8;
        }}

    """


def _paint_window_shadow(widget: QWidget, root: QFrame) -> None:
    if not USE_TRANSLUCENT_FRAME:
        return
    p = QPainter(widget)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    base = QRectF(root.geometry()).translated(0, 2)
    for spread, alpha in ((13, 6), (10, 9), (7, 12), (4, 15), (2, 18)):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(15, 23, 42, alpha))
        p.drawRoundedRect(
            base.adjusted(-spread, -spread, spread, spread),
            18 + spread * 0.6,
            18 + spread * 0.6,
        )
    p.end()


# ---------------------------------------------------------------------------
# Startup API Key Gate Window
# ---------------------------------------------------------------------------


class ApiKeyGateWindow(QWidget):
    unlocked = Signal()

    def __init__(self, secret_buf: SecretKeyBuffer, app_icon: QIcon):
        super().__init__()
        self._secret_buf = secret_buf
        self._show_key = False

        self.setWindowTitle("Studio — API Key Required")
        self.setWindowIcon(app_icon)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        if USE_TRANSLUCENT_FRAME:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.setFixedSize(460 + SHADOW_MARGIN * 2, 420 + SHADOW_MARGIN * 2)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN)

        self.root = QFrame()
        self.root.setObjectName("rootFrame")
        outer.addWidget(self.root)

        rl = QVBoxLayout(self.root)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)

        self.title_bar = TitleBar(
            self, "Studio", app_icon, initial_pill="KEY REQUIRED"
        )
        rl.addWidget(self.title_bar)

        body = QVBoxLayout()
        body.setContentsMargins(34, 28, 34, 28)
        body.setSpacing(12)
        rl.addLayout(body, 1)

        hero = QLabel()
        hero.setPixmap(make_shield_lock_hero_pixmap())
        hero.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body.addWidget(hero)

        heading = QLabel("Enter Gemini API Key")
        heading.setObjectName("heroTitle")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body.addWidget(heading)

        sub = QLabel("Kept only in memory for this session. Cleared on exit.")
        sub.setObjectName("heroSubtitle")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body.addWidget(sub)

        body.addSpacing(4)

        self.key_frame = QFrame()
        self.key_frame.setObjectName("inputCapsule")
        self.key_frame.setProperty("focused", False)
        self.key_frame.setFixedHeight(44)
        kl = QHBoxLayout(self.key_frame)
        kl.setContentsMargins(10, 0, 6, 0)
        kl.setSpacing(6)

        key_lbl = QLabel()
        key_lbl.setPixmap(make_key_icon("#64748B").pixmap(18, 18))
        kl.addWidget(key_lbl)

        self.key_edit = QLineEdit()
        self.key_edit.setObjectName("capsuleEdit")
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_edit.setPlaceholderText("Paste your Google AI Studio key")
        self.key_edit.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, False)
        self.key_edit.installEventFilter(self)
        self.key_edit.returnPressed.connect(self._unlock)
        kl.addWidget(self.key_edit, 1)

        self.eye_btn = QPushButton()
        self.eye_btn.setObjectName("capsuleRightBtn")
        self.eye_btn.setIcon(make_eye_icon(False, "#64748B"))
        self.eye_btn.setIconSize(QSize(18, 18))
        self.eye_btn.setFixedSize(30, 30)
        self.eye_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.eye_btn.setToolTip("Show / hide API key")
        self.eye_btn.clicked.connect(self._toggle_visibility)
        kl.addWidget(self.eye_btn)

        body.addWidget(self.key_frame)

        opts = QHBoxLayout()
        self.wipe_clip_cb = QCheckBox("Clear clipboard after unlock")
        self.wipe_clip_cb.setChecked(True)
        opts.addWidget(self.wipe_clip_cb)
        opts.addStretch(1)
        note = QLabel("Never saved to disk")
        note.setObjectName("microHint")
        opts.addWidget(note)
        body.addLayout(opts)

        self.err_lbl = QLabel("")
        self.err_lbl.setObjectName("errorInline")
        self.err_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.err_lbl.setVisible(False)
        body.addWidget(self.err_lbl)

        body.addStretch(1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        exit_btn = QPushButton("EXIT")
        exit_btn.setObjectName("secondaryBtn")
        exit_btn.setFixedHeight(46)
        exit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        exit_btn.clicked.connect(self.close)
        btn_row.addWidget(exit_btn, 5)

        unlock_btn = QPushButton("UNLOCK STUDIO")
        unlock_btn.setObjectName("primaryBtn")
        unlock_btn.setFixedHeight(46)
        unlock_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        unlock_btn.clicked.connect(self._unlock)
        btn_row.addWidget(unlock_btn, 6)

        body.addLayout(btn_row)
        self.root.setStyleSheet(build_stylesheet())

    def paintEvent(self, event) -> None:
        if USE_TRANSLUCENT_FRAME:
            _paint_window_shadow(self, self.root)
        else:
            super().paintEvent(event)

    def eventFilter(self, obj, event) -> bool:
        if obj is self.key_edit:
            if event.type() == QEvent.Type.FocusIn:
                self.key_frame.setProperty("focused", True)
                self.key_frame.style().unpolish(self.key_frame)
                self.key_frame.style().polish(self.key_frame)
            elif event.type() == QEvent.Type.FocusOut:
                self.key_frame.setProperty("focused", False)
                self.key_frame.style().unpolish(self.key_frame)
                self.key_frame.style().polish(self.key_frame)
        return super().eventFilter(obj, event)

    def _toggle_visibility(self) -> None:
        self._show_key = not self._show_key
        self.key_edit.setEchoMode(
            QLineEdit.EchoMode.Normal if self._show_key else QLineEdit.EchoMode.Password
        )
        self.eye_btn.setIcon(make_eye_icon(self._show_key, "#64748B"))

    def prepare_fresh(self) -> None:
        self._show_key = False
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.eye_btn.setIcon(make_eye_icon(False, "#64748B"))
        self.key_edit.setText("")
        self.key_edit.clear()
        self.err_lbl.setVisible(False)
        self.key_edit.setFocus()

    def _unlock(self) -> None:
        raw = self.key_edit.text()
        try:
            self._secret_buf.set(raw)
        except ValueError as exc:
            self.err_lbl.setText(str(exc))
            self.err_lbl.setVisible(True)
            return

        if self.wipe_clip_cb.isChecked():
            cb = QApplication.clipboard()
            if cb is not None and self._secret_buf.matches(cb.text()):
                cb.clear()

        self.key_edit.setText("")
        self.key_edit.clear()
        self._show_key = False
        self.err_lbl.setVisible(False)
        self.unlocked.emit()


# ---------------------------------------------------------------------------
# Main Studio Workspace
# ---------------------------------------------------------------------------


class StudyGuideWindow(QWidget):
    lock_requested = Signal()

    def __init__(self, secret_buf: SecretKeyBuffer, app_icon: QIcon):
        super().__init__()
        self._secret_buf = secret_buf
        self._app_icon = app_icon
        self._worker: StudyGuideWorker | EngineWorker | None = None
        self._engine_mode: str = "legacy"  # "legacy" | "v2"
        self._last_chunk_telemetry: dict[str, Any] | None = None
        self._sha_cache: dict[tuple[str, int, int], str] = {}
        self._v2_run_dir: Path | None = None
        self._v2_extracted_count: int = 0
        self._v2_pending_count: int = 0
        self._v2_pill_override: tuple[str, str] | None = None
        self._fuser_win: QWidget | None = None
        self._book_path: Path | None = None
        self._book_pages = 0
        self._book_valid = False
        self._result_path: Path | None = None
        self._current_state: dict[str, Any] = default_progress_state()
        self._prompt_dirty = False

        self.setWindowTitle("Studio")
        self.setWindowIcon(app_icon)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        if USE_TRANSLUCENT_FRAME:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.resize(920 + SHADOW_MARGIN * 2, 740 + SHADOW_MARGIN * 2)
        self.setMinimumSize(840 + SHADOW_MARGIN * 2, 725 + SHADOW_MARGIN * 2)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN)

        self.root = QFrame()
        self.root.setObjectName("rootFrame")
        outer.addWidget(self.root)

        rl = QVBoxLayout(self.root)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)

        self.title_bar = TitleBar(
            self,
            "Studio",
            app_icon,
            initial_pill="Ready",
            show_lock_btn=True,
            show_mode_toggle=True,
        )
        self.title_bar.lock_requested.connect(self._on_lock_clicked)
        self.title_bar.mode_changed.connect(self._on_engine_mode_changed)

        rl.addWidget(self.title_bar)

        body = QVBoxLayout()
        body.setContentsMargins(22, 12, 22, 6)
        body.setSpacing(9)
        rl.addLayout(body, 1)

        # ---- Two-Column Upper Workspace ----
        cols = QHBoxLayout()
        cols.setSpacing(18)

        # Left column: Editable prompt
        left = QVBoxLayout()
        left.setSpacing(6)

        prompt_hdr = QHBoxLayout()
        prompt_hdr.setContentsMargins(4, 0, 2, 0)
        self.prompt_cap_lbl = QLabel("STUDY GUIDE PROMPT")
        self.prompt_cap_lbl.setObjectName("sectionCaption")
        prompt_hdr.addWidget(self.prompt_cap_lbl)
        prompt_hdr.addStretch(1)

        self.load_prompt_btn = QPushButton("Load")
        self.load_prompt_btn.setObjectName("chipBtn")
        self.load_prompt_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.load_prompt_btn.clicked.connect(self._load_prompt_dialog)
        prompt_hdr.addWidget(self.load_prompt_btn)

        self.reset_prompt_btn = QPushButton("Reset")
        self.reset_prompt_btn.setObjectName("chipBtn")
        self.reset_prompt_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_prompt_btn.clicked.connect(self._reset_prompt)
        prompt_hdr.addWidget(self.reset_prompt_btn)

        self.save_prompt_btn = QPushButton("Save")
        self.save_prompt_btn.setObjectName("chipBtn")
        self.save_prompt_btn.setProperty("dirty", False)
        self.save_prompt_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_prompt_btn.clicked.connect(self._save_prompt)
        prompt_hdr.addWidget(self.save_prompt_btn)
        left.addLayout(prompt_hdr)

        self.prompt_frame = QFrame()
        self.prompt_frame.setObjectName("promptFrame")
        self.prompt_frame.setProperty("focused", False)
        pfl = QVBoxLayout(self.prompt_frame)
        pfl.setContentsMargins(2, 2, 2, 2)

        self.prompt_edit = QPlainTextEdit()
        self.prompt_edit.setObjectName("promptEdit")
        self.prompt_edit.setPlaceholderText("Write instructions for Gemini...")
        self.prompt_edit.installEventFilter(self)
        self.prompt_edit.textChanged.connect(self._mark_prompt_dirty)
        pfl.addWidget(self.prompt_edit)
        left.addWidget(self.prompt_frame, 1)

        cols.addLayout(left, 54)

        # Right column: Book, Settings, API Usage & State, Action buttons
        right = QVBoxLayout()
        right.setSpacing(7)

        self.drop_zone = BookDropZone()
        self.drop_zone.select_requested.connect(self._browse_book_pdf)
        self.drop_zone.pdf_selected.connect(self._set_book_path)
        self.drop_zone.cleared.connect(self._on_book_cleared)
        right.addWidget(self.drop_zone)

        path_block = QVBoxLayout()
        path_block.setSpacing(4)
        bp_cap = QLabel("BOOK PATH")
        bp_cap.setObjectName("sectionCaption")
        path_block.addWidget(bp_cap)

        self.path_frame = QFrame()
        self.path_frame.setObjectName("inputCapsule")
        self.path_frame.setProperty("focused", False)
        self.path_frame.setFixedHeight(38)
        pl = QHBoxLayout(self.path_frame)
        pl.setContentsMargins(0, 0, 6, 0)
        pl.setSpacing(0)

        self.browse_book_btn = QPushButton()
        self.browse_book_btn.setObjectName("capsuleIconBtn")
        self.browse_book_btn.setIcon(make_output_icon("#2563EB"))
        self.browse_book_btn.setIconSize(QSize(18, 18))
        self.browse_book_btn.setFixedSize(38, 36)
        self.browse_book_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.browse_book_btn.setToolTip("Select book PDF")
        self.browse_book_btn.clicked.connect(self._browse_book_pdf)
        pl.addWidget(self.browse_book_btn)

        self.book_edit = QLineEdit()
        self.book_edit.setObjectName("capsuleEdit")
        self.book_edit.setPlaceholderText("books/book.pdf")
        self.book_edit.installEventFilter(self)
        self.book_edit.editingFinished.connect(self._on_book_edit_committed)
        pl.addWidget(self.book_edit, 1)

        path_block.addWidget(self.path_frame)
        right.addLayout(path_block)

        # Compact Run & Cost Rate Settings Card
        settings = QFrame()
        settings.setObjectName("settingsCard")
        settings.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        sg = QGridLayout(settings)
        sg.setContentsMargins(12, 8, 12, 8)
        sg.setHorizontalSpacing(8)
        sg.setVerticalSpacing(6)

        self.lbl_chunk = QLabel("Pages / chunk")
        self.lbl_chunk.setObjectName("settingLabel")
        self.chunk_spin = QSpinBox()
        self.chunk_spin.setRange(1, 60)
        self.chunk_spin.setValue(5)
        self.chunk_spin.setFixedHeight(28)
        self.chunk_spin.setFixedWidth(64)

        lbl_delay = QLabel("Delay (s)")
        lbl_delay.setObjectName("settingLabel")
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(0, 60)
        self.delay_spin.setValue(15)
        self.delay_spin.setFixedHeight(28)
        self.delay_spin.setFixedWidth(64)

        sg.addWidget(self.lbl_chunk, 0, 0)
        sg.addWidget(self.chunk_spin, 0, 1)
        sg.addWidget(lbl_delay, 0, 2)
        sg.addWidget(self.delay_spin, 0, 3)

        lbl_model = QLabel("Model")
        lbl_model.setObjectName("settingLabel")
        self.model_combo = CleanComboBox()
        self.model_combo.setEditable(True)
        self.model_combo.addItems([DEFAULT_MODEL, "gemini-3.8-flash"])
        self.model_combo.setCurrentText(DEFAULT_MODEL)
        sg.addWidget(lbl_model, 1, 0)
        sg.addWidget(self.model_combo, 1, 1, 1, 3)

        lbl_think = QLabel("Thinking")
        lbl_think.setObjectName("settingLabel")
        self.thinking_combo = CleanComboBox()
        self.thinking_combo.setMinimumWidth(90)

        lbl_media = QLabel("Media")
        lbl_media.setObjectName("settingLabel")
        self.media_res_combo = CleanComboBox()
        self.media_res_combo.setMinimumWidth(98)
        for label, value in MEDIA_RES_OPTIONS:
            self.media_res_combo.addItem(label, value)
        default_media_idx = self.media_res_combo.findData(DEFAULT_MEDIA_RESOLUTION)
        self.media_res_combo.setCurrentIndex(max(0, default_media_idx))

        sg.addWidget(lbl_think, 2, 0)
        sg.addWidget(self.thinking_combo, 2, 1)
        sg.addWidget(lbl_media, 2, 2)
        sg.addWidget(self.media_res_combo, 2, 3)

        lbl_in = QLabel("$/1M In")
        lbl_in.setObjectName("settingLabel")
        self.in_rate_spin = QDoubleSpinBox()
        self.in_rate_spin.setRange(0.0, 500.0)
        self.in_rate_spin.setDecimals(3)
        self.in_rate_spin.setSingleStep(0.05)
        self.in_rate_spin.setValue(INPUT_COST_PER_1M)
        self.in_rate_spin.setFixedHeight(28)
        self.in_rate_spin.setToolTip("Set both rates to 0.000 for free-tier quota tracking")
        self.in_rate_spin.valueChanged.connect(self._on_rates_changed)

        lbl_out = QLabel("$/1M Out")
        lbl_out.setObjectName("settingLabel")
        self.out_rate_spin = QDoubleSpinBox()
        self.out_rate_spin.setRange(0.0, 500.0)
        self.out_rate_spin.setDecimals(3)
        self.out_rate_spin.setSingleStep(0.25)
        self.out_rate_spin.setValue(OUTPUT_COST_PER_1M)
        self.out_rate_spin.setFixedHeight(28)
        self.out_rate_spin.setToolTip(
            "Applies to output + thinking tokens. Set both to 0.000 for free tier."
        )
        self.out_rate_spin.valueChanged.connect(self._on_rates_changed)

        sg.addWidget(lbl_in, 3, 0)
        sg.addWidget(self.in_rate_spin, 3, 1)
        sg.addWidget(lbl_out, 3, 2)
        sg.addWidget(self.out_rate_spin, 3, 3)

        self.test_only_cb = CleanCheckBox("Test first chunk only")
        self.test_only_cb.setChecked(True)
        self.test_only_cb.setToolTip(
            "Processes only the next single chunk so you can verify formatting before a full run"
        )
        sg.addWidget(self.test_only_cb, 4, 0, 1, 4)

        sg.setColumnStretch(1, 1)
        sg.setColumnStretch(3, 1)

        self.model_combo.currentTextChanged.connect(self._sync_thinking_options)
        self._sync_thinking_options(
            self.model_combo.currentText(), preferred=DEFAULT_THINKING_LEVEL
        )

        right.addWidget(settings)


        # API Usage & Incremental State Card
        self.usage_card = UsageTelemetryCard()
        self.usage_card.reset_pages_requested.connect(self._reset_pages_keep_usage)
        self.usage_card.clear_ledger_requested.connect(self._clear_all_state)
        right.addWidget(self.usage_card)

        right.addStretch(1)

        # Side-by-side FUSE PDFs & PROCESS BOOK row
        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)

        self.fuse_btn = QPushButton("  FUSE PDFs")
        self.fuse_btn.setObjectName("secondaryBtn")
        self.fuse_btn.setIcon(make_merge_icon("#334155"))
        self.fuse_btn.setIconSize(QSize(15, 15))
        self.fuse_btn.setFixedHeight(40)
        self.fuse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fuse_btn.clicked.connect(self._open_fuser)
        actions_row.addWidget(self.fuse_btn, 4)

        self.process_btn = QPushButton("  PROCESS BOOK")
        self.process_btn.setObjectName("primaryBtn")
        self.process_btn.setIcon(make_play_icon("#FFFFFF"))
        self.process_btn.setIconSize(QSize(13, 13))
        self.process_btn.setFixedHeight(40)
        self.process_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.process_btn.clicked.connect(self._on_process_or_stop)
        actions_row.addWidget(self.process_btn, 6)

        right.addLayout(actions_row)
        cols.addLayout(right, 46)
        body.addLayout(cols, 1)

        # ---- Bottom Full-Width Progress, Banner & Dual Footer ----
        prog_block = QVBoxLayout()
        prog_block.setSpacing(5)
        prog_hdr = QHBoxLayout()
        prog_hdr.setContentsMargins(4, 0, 4, 0)
        pr_cap = QLabel("PROGRESS")
        pr_cap.setObjectName("sectionCaption")
        self.prog_status = QLabel("Idle")
        self.prog_status.setObjectName("microHint")
        prog_hdr.addWidget(pr_cap)
        prog_hdr.addStretch(1)
        prog_hdr.addWidget(self.prog_status)
        prog_block.addLayout(prog_hdr)

        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("studyProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setTextVisible(False)
        prog_block.addWidget(self.progress_bar)
        body.addLayout(prog_block)

        self.banner = StatusBanner()
        body.addWidget(self.banner)

        footer = QHBoxLayout()
        footer.setSpacing(14)

        self.out_folder_btn = QPushButton("OUTPUT FOLDER")
        self.out_folder_btn.setObjectName("secondaryBtn")
        self.out_folder_btn.setFixedHeight(42)
        self.out_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.out_folder_btn.clicked.connect(self._open_output_folder)
        footer.addWidget(self.out_folder_btn, 3)

        self.reexport_btn = QPushButton("RE-EXPORT")
        self.reexport_btn.setObjectName("secondaryBtn")
        self.reexport_btn.setFixedHeight(42)
        self.reexport_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reexport_btn.setToolTip(
            "Re-run Stage 3 verification + Stage 4 synthesis + PDF export from state.db (0 API tokens)"
        )
        self.reexport_btn.setVisible(False)
        self.reexport_btn.clicked.connect(self._on_reexport_clicked)
        footer.addWidget(self.reexport_btn, 3)

        self.open_result_btn = QPushButton("OPEN RESULT")
        self.open_result_btn.setObjectName("primaryBtn")
        self.open_result_btn.setFixedHeight(42)
        self.open_result_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_result_btn.setEnabled(False)
        self.open_result_btn.clicked.connect(self._open_result)
        footer.addWidget(self.open_result_btn, 6)
        body.addLayout(footer)

        grip_row = QHBoxLayout()
        grip_row.setContentsMargins(0, 0, 8, 5)
        grip_row.addStretch()
        grip = QSizeGrip(self)
        grip.setFixedSize(12, 12)
        grip_row.addWidget(grip)
        rl.addLayout(grip_row)

        self.root.setStyleSheet(build_stylesheet())
        self._load_prompt_from_disk()
        self._autoload_default_book()
        self._refresh_controls()

    def _sync_thinking_options(
        self, model_name: str, *, preferred: str | None = None
    ) -> None:
        name = model_name.strip().lower()
        current = preferred if preferred is not None else self.thinking_combo.currentText()
        if "hydrogen" in name:
            levels = ["low", "medium", "high", "xhigh"]
        elif "flash-lite" in name:
            levels = ["minimal", "low", "medium", "high"]
        else:
            levels = ["low", "medium", "high"]

        self.thinking_combo.blockSignals(True)
        self.thinking_combo.clear()
        self.thinking_combo.addItems(levels)
        if current in levels:
            self.thinking_combo.setCurrentText(current)
        elif "high" in levels:
            self.thinking_combo.setCurrentText("high")
        else:
            self.thinking_combo.setCurrentIndex(0)
        self.thinking_combo.setEnabled(levels != ["off"])
        self.thinking_combo.blockSignals(False)


    def paintEvent(self, event) -> None:
        if USE_TRANSLUCENT_FRAME:
            _paint_window_shadow(self, self.root)
        else:
            super().paintEvent(event)

    def eventFilter(self, obj, event) -> bool:
        target_frame = None
        if obj is self.prompt_edit:
            target_frame = self.prompt_frame
        elif obj is self.book_edit:
            target_frame = self.path_frame

        if target_frame is not None:
            if event.type() == QEvent.Type.FocusIn:
                if obj is self.prompt_edit and self.prompt_edit.isReadOnly():
                    return super().eventFilter(obj, event)
                target_frame.setProperty("focused", True)
                target_frame.style().unpolish(target_frame)
                target_frame.style().polish(target_frame)
            elif event.type() == QEvent.Type.FocusOut:
                target_frame.setProperty("focused", False)
                target_frame.style().unpolish(target_frame)
                target_frame.style().polish(target_frame)
        return super().eventFilter(obj, event)

    # ---- Derived Paths & State Helpers ----

    def _paths_for_book(self, book_path: Path) -> tuple[Path, Path, Path]:
        stem = book_path.stem
        return (
            OUTPUT_DIR / f"{stem}_study_guide.md",
            OUTPUT_DIR / f"{stem}_study_guide.pdf",
            OUTPUT_DIR / f"{stem}_progress.json",
        )

    def _free_tier_rates(self) -> bool:
        return self.in_rate_spin.value() == 0.0 and self.out_rate_spin.value() == 0.0

    def _pdf_sha256(self, path: Path) -> str:
        st = path.stat()
        key = (str(path.resolve()), st.st_mtime_ns, st.st_size)
        if key not in self._sha_cache:
            self._sha_cache[key] = sha256_file(path)
        return self._sha_cache[key]

    def _on_engine_mode_changed(self, mode: str) -> None:
        if mode == self._engine_mode:
            return
        if self._worker is not None and self._worker.isRunning():
            self.title_bar.set_mode(self._engine_mode)
            return
        self._engine_mode = mode
        self._last_chunk_telemetry = None
        self.banner.setVisible(False)
        self._refresh_book_state()
        self._refresh_controls()

    def _on_rates_changed(self) -> None:
        self.usage_card.update_view(
            self._current_state,
            self._book_pages,
            last_chunk_telemetry=self._last_chunk_telemetry,
            free_tier_rates=self._free_tier_rates(),
            pill_override=self._v2_pill_override if self._engine_mode == "v2" else None,
        )

    def _refresh_book_state(self) -> None:
        self._last_chunk_telemetry = None
        self._v2_run_dir = None
        self._v2_extracted_count = 0
        self._v2_pending_count = 0
        self._v2_pill_override = None

        if not self._book_path or not self._book_valid:
            self._current_state = (
                empty_v2_snapshot(0).ui_state
                if self._engine_mode == "v2"
                else default_progress_state()
            )
            self.usage_card.set_ledger_tooltip(None)
            self.usage_card.update_view(
                self._current_state,
                0,
                free_tier_rates=self._free_tier_rates(),
                pill_override=None,
            )
            self.progress_bar.setValue(0)
            self.prog_status.setText("Idle")
            return

        if self._engine_mode == "v2":
            try:
                sha = self._pdf_sha256(self._book_path)
                snap = load_v2_snapshot_for_pdf(RUNS_DIR, sha, self._book_pages)
            except Exception as exc:
                snap = empty_v2_snapshot(self._book_pages)
                self.banner.show_message("error", "Could not inspect Engine v2 workspace", str(exc))

            self._v2_run_dir = snap.run_dir
            self._v2_extracted_count = snap.extracted_count
            self._v2_pending_count = len(snap.pending_pages)
            self._v2_pill_override = snap.pill_override
            self._current_state = snap.ui_state
            self.usage_card.set_ledger_tooltip(
                snap.run_dir / "state.db" if snap.run_dir else RUNS_DIR
            )
            self.usage_card.update_view(
                snap.ui_state,
                self._book_pages,
                free_tier_rates=self._free_tier_rates(),
                pill_override=snap.pill_override,
            )

            if snap.pdf_path is not None:
                self._result_path = snap.pdf_path
            elif snap.md_path is not None:
                self._result_path = snap.md_path
            else:
                self._result_path = None

            done = snap.extracted_count
            run_name = snap.run_dir.name if snap.run_dir is not None else "workspace"
            if done == 0 and not snap.failed_pages:
                self.progress_bar.setValue(0)
                self.prog_status.setText(f"Engine v2 ready • 0 of {self._book_pages} pages")
            elif done == 0 and snap.failed_pages:
                self.progress_bar.setValue(0)
                self.prog_status.setText(
                    f"Engine v2 • {len(snap.failed_pages)} failed page(s) pending retry"
                )
                self.banner.show_message(
                    "warning",
                    f"Loaded {run_name} — {len(snap.failed_pages)} failed page(s) to retry",
                    f"Workspace: {snap.run_dir}\nFailed: {snap.failed_pages}",
                    snap.run_dir,
                )
            elif done < self._book_pages:
                pct = int((done / self._book_pages) * 100) if self._book_pages else 0
                self.progress_bar.setValue(pct)
                self.prog_status.setText(
                    f"Engine v2 resume • {done}/{self._book_pages} extracted • {len(snap.pending_pages)} pending"
                )
                self.banner.show_message(
                    "success",
                    f"Loaded {run_name} — {done} pages cached (0 tokens wasted)",
                    f"Workspace: {snap.run_dir}\nQA-flagged: {snap.qa_flagged_count} | Failed: {snap.failed_pages}",
                    snap.run_dir,
                )
            else:
                self.progress_bar.setValue(100)
                self.prog_status.setText(
                    f"All {self._book_pages}/{self._book_pages} pages extracted • Re-Export ready (0 tok)"
                )
            return

        md_path, pdf_path, prog_path = self._paths_for_book(self._book_path)
        self.usage_card.set_ledger_tooltip(prog_path)

        try:
            state = load_progress(prog_path)
        except ValueError as exc:
            self._current_state = default_progress_state()
            self.usage_card.update_view(
                self._current_state,
                self._book_pages,
                free_tier_rates=self._free_tier_rates(),
            )
            self.banner.show_message("error", f"State file error: {prog_path.name}", str(exc), prog_path)
            return

        self._current_state = state
        self.usage_card.update_view(
            state, self._book_pages, free_tier_rates=self._free_tier_rates()
        )

        # Expose existing output so OPEN RESULT works right away
        if pdf_path.is_file():
            self._result_path = pdf_path
        elif md_path.is_file():
            self._result_path = md_path
        else:
            self._result_path = None

        last_p = int(state["last_processed_page"])
        if last_p == 0:
            self.progress_bar.setValue(0)
            self.prog_status.setText(f"Ready • 0 of {self._book_pages} pages")
        elif last_p < self._book_pages:
            sec = str(state.get("current_section", "") or "").strip()
            sec_note = f" • § {sec[:38]}" if sec else ""
            pct = int((last_p / self._book_pages) * 100)
            self.progress_bar.setValue(pct)
            self.prog_status.setText(
                f"Will resume at p. {last_p + 1} of {self._book_pages} • {pct}%{sec_note}"
            )
            self.banner.show_message(
                "success",
                f"Loaded {prog_path.name} — skips pages 1–{last_p} (0 tokens wasted)",
                f"Incremental resume active.\nNext run starts at page {last_p + 1} of {self._book_pages}.\nLedger: {prog_path}",
                prog_path,
            )
        elif last_p == self._book_pages:
            self.progress_bar.setValue(100)
            self.prog_status.setText(
                f"Up to date — {self._book_pages}/{self._book_pages} pages • 100%"
            )
        else:
            self.progress_bar.setValue(0)
            self.prog_status.setText(
                f"Saved page ({last_p}) exceeds PDF ({self._book_pages})"
            )
            self.banner.show_message(
                "warning",
                f"Saved progress (p. {last_p}) exceeds {self._book_path.name} ({self._book_pages} p.)",
                "The PDF appears shorter than the saved progress ledger. Click 'Reset Pages' to restart safely.",
                prog_path,
            )

    def _reset_pages_keep_usage(self) -> None:
        if not self._book_path:
            return
        if self._engine_mode == "v2":
            if self._v2_run_dir is None:
                return
            msg = QMessageBox(self)
            msg.setWindowTitle("Reset Engine v2 Pages")
            msg.setIcon(QMessageBox.Icon.Question)
            msg.setText(
                f"Reset extracted pages and records for {self._book_path.name}?\n"
                "Telemetry & lifetime cost totals in state.db will be kept."
            )
            archive_cb = QCheckBox("Archive existing final_study_guide.md (.bak)")
            archive_cb.setChecked(True)
            msg.setCheckBox(archive_cb)
            msg.setStandardButtons(
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
            )
            if msg.exec() != QMessageBox.StandardButton.Yes:
                return
            try:
                reset_v2_pages_keep_usage(
                    self._v2_run_dir,
                    self._pdf_sha256(self._book_path),
                    archive_md=archive_cb.isChecked(),
                )
            except Exception as exc:
                self.banner.show_message("error", "Reset failed", str(exc))
                return
            self._refresh_book_state()
            self._refresh_controls()
            self.banner.show_message(
                "success",
                f"Reset v2 pages for {self._book_path.name} (telemetry preserved)",
                str(self._v2_run_dir),
                self._v2_run_dir,
            )
            return
        md_path, _pdf_path, prog_path = self._paths_for_book(self._book_path)

        msg = QMessageBox(self)
        msg.setWindowTitle("Reset Page Progress")
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setText(
            f"Reset 'last_processed_page' to 0 for {self._book_path.name}?\n"
            "Your lifetime API usage & cost totals will be kept."
        )
        archive_cb = QCheckBox(f"Archive existing {md_path.name} (.bak) so Page 1 starts clean")
        archive_cb.setChecked(md_path.is_file())
        archive_cb.setEnabled(md_path.is_file())
        msg.setCheckBox(archive_cb)
        msg.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        if msg.exec() != QMessageBox.StandardButton.Yes:
            return

        if archive_cb.isChecked() and md_path.is_file():
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            bak_path = md_path.with_name(f"{md_path.stem}_{stamp}.md.bak")
            shutil.move(str(md_path), str(bak_path))

        try:
            self._current_state = reset_progress_pages(prog_path)
        except ValueError:
            self._current_state = reset_progress_all(prog_path)

        self.usage_card.update_view(
            self._current_state,
            self._book_pages,
            free_tier_rates=self._free_tier_rates(),
        )
        self.progress_bar.setValue(0)
        self.prog_status.setText(f"Page counter reset • 0 of {self._book_pages} pages")
        self.banner.show_message(
            "success",
            f"Reset pages for {self._book_path.name} (API usage ledger preserved)",
            str(prog_path),
            prog_path,
        )
        self._refresh_controls()

    def _clear_all_state(self) -> None:
        if not self._book_path:
            return
        if self._engine_mode == "v2":
            if self._v2_run_dir is None:
                return
            reply = QMessageBox.question(
                self,
                "Delete Engine v2 Run",
                f"Delete the entire run workspace and token ledger:\n{self._v2_run_dir.name}?",
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
            try:
                delete_v2_run_workspace(self._v2_run_dir)
            except Exception as exc:
                self.banner.show_message("error", "Could not delete run folder", str(exc))
                return
            self._result_path = None
            self._refresh_book_state()
            self._refresh_controls()
            self.banner.show_message("warning", "Deleted Engine v2 run workspace.")
            return
        _md_path, _pdf_path, prog_path = self._paths_for_book(self._book_path)
        reply = QMessageBox.question(
            self,
            "Clear Ledger & Progress",
            f"Reset BOTH page progress AND lifetime token/cost totals in\n{prog_path.name}?",
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._current_state = reset_progress_all(prog_path)
        self.usage_card.update_view(
            self._current_state,
            self._book_pages,
            free_tier_rates=self._free_tier_rates(),
        )
        self.progress_bar.setValue(0)
        self.prog_status.setText("Ledger cleared • Idle")
        self.banner.show_message("warning", f"Cleared {prog_path.name}", str(prog_path), prog_path)
        self._refresh_controls()

    # ---- Prompt Management ----

    def _load_prompt_from_disk(self) -> None:
        text = PROMPT_FILE.read_text(encoding="utf-8") if PROMPT_FILE.is_file() else DEFAULT_PROMPT
        self.prompt_edit.blockSignals(True)
        self.prompt_edit.setPlainText(text)
        self.prompt_edit.blockSignals(False)
        self._set_prompt_dirty(False)

    def _mark_prompt_dirty(self) -> None:
        self._set_prompt_dirty(True)

    def _set_prompt_dirty(self, dirty: bool) -> None:
        self._prompt_dirty = dirty
        self.save_prompt_btn.setText("Save*" if dirty else "Save")
        self.save_prompt_btn.setProperty("dirty", dirty)
        self.save_prompt_btn.style().unpolish(self.save_prompt_btn)
        self.save_prompt_btn.style().polish(self.save_prompt_btn)

    def _save_prompt(self) -> None:
        PROMPT_FILE.write_text(self.prompt_edit.toPlainText(), encoding="utf-8")
        self._set_prompt_dirty(False)
        self.banner.show_message(
            "success", f"Saved prompt to {PROMPT_FILE.name}", str(PROMPT_FILE), PROMPT_FILE
        )

    def _load_prompt_dialog(self) -> None:
        chosen, _ = QFileDialog.getOpenFileName(
            self, "Load Prompt File", str(BASE_DIR), "Text / Markdown (*.txt *.md);;All Files (*)"
        )
        if chosen:
            text = Path(chosen).read_text(encoding="utf-8")
            self.prompt_edit.setPlainText(text)
            self._set_prompt_dirty(True)

    def _reset_prompt(self) -> None:
        self.prompt_edit.setPlainText(DEFAULT_PROMPT)
        self._set_prompt_dirty(True)

    # ---- Book Selection & PDF Fuser ----

    def _autoload_default_book(self) -> None:
        preferred = BOOKS_DIR / "book.pdf"
        if preferred.is_file():
            self._set_book_path(preferred)
            return
        pdfs = sorted(BOOKS_DIR.glob("*.pdf"))
        if len(pdfs) == 1:
            self._set_book_path(pdfs[0])

    def _browse_book_pdf(self) -> None:
        chosen, _ = QFileDialog.getOpenFileName(
            self, "Select Source Book PDF", str(BOOKS_DIR), "PDF Files (*.pdf)"
        )
        if chosen:
            self._set_book_path(Path(chosen))

    def _on_book_edit_committed(self) -> None:
        raw = self.book_edit.text().strip().strip('"')
        if not raw:
            self.drop_zone.clear()
            return
        candidate = Path(raw).expanduser()
        if not candidate.is_absolute():
            candidate = BASE_DIR / candidate
        self._set_book_path(candidate)

    def _set_book_path(self, path: Path) -> None:
        self._book_path = path
        try:
            display = str(path.relative_to(BASE_DIR))
        except ValueError:
            display = str(path)
        self.book_edit.blockSignals(True)
        self.book_edit.setText(display)
        self.book_edit.blockSignals(False)

        if not path.is_file():
            self._book_valid = False
            self._book_pages = 0
            self.title_bar.set_pill("File missing", False)
            self.banner.show_message("error", f"PDF not found: {path.name}", str(path))
            self._refresh_book_state()
            self._refresh_controls()
            return

        pages, size_bytes, encrypted, read_err = inspect_pdf(path)
        self.drop_zone.set_pdf(path, pages, size_bytes, encrypted, read_err)
        self._book_valid = not encrypted and not read_err and pages > 0
        self._book_pages = pages if self._book_valid else 0

        if self._book_valid:
            self.title_bar.set_pill(f"{pages} {'page' if pages == 1 else 'pages'}", True)
            self.banner.setVisible(False)
        else:
            self.title_bar.set_pill("Check PDF", False)

        self._refresh_book_state()
        self._refresh_controls()

    def _on_book_cleared(self) -> None:
        self._book_path = None
        self._book_pages = 0
        self._book_valid = False
        self._result_path = None
        self.book_edit.blockSignals(True)
        self.book_edit.clear()
        self.book_edit.blockSignals(False)
        self.title_bar.set_pill("Ready", False)
        self._refresh_book_state()
        self._refresh_controls()

    def _open_fuser(self) -> None:
        if EmbeddedFuserWindow is not None and not PREFER_EXTERNAL_FUSER_EXE:
            self._fuser_win = EmbeddedFuserWindow(BOOKS_DIR)
            self._fuser_win.fused_ready.connect(self._on_fused_pdf_ready)
            self._fuser_win.show()
            return

        if EXTERNAL_FUSER_EXE.is_file():
            try:
                subprocess.Popen([str(EXTERNAL_FUSER_EXE)], cwd=str(BOOKS_DIR), shell=False)
                self.banner.show_message(
                    "warning",
                    "Launched PDF Fuser.exe — select the fused PDF once saved.",
                    f"Expected tool: {EXTERNAL_FUSER_EXE}",
                    BOOKS_DIR,
                )
            except Exception as exc:
                self.banner.show_message("error", "Could not launch PDF Fuser.exe", str(exc))
            return

        self.banner.show_message(
            "error",
            "Neither pdf_fuser.py nor PDF Fuser.exe was found.",
            f"Place pdf_fuser.py or PDF Fuser.exe inside:\n{BASE_DIR}",
            BASE_DIR,
        )

    def _on_fused_pdf_ready(self, path_str: str) -> None:
        fused = Path(path_str)
        if fused.is_file():
            self._set_book_path(fused)
            self.banner.show_message(
                "success", f"Loaded fused PDF: {fused.name}", str(fused), fused
            )

    # ---- Processing Pipeline ----

    def _start_v2_worker(self, mode: str) -> None:
        assert self._book_path is not None
        self.banner.setVisible(False)
        self.prog_status.setText(
            "Re-verifying & synthesizing (0 tokens)..."
            if mode == "reexport"
            else "Opening Engine v2 workspace..."
        )
        self._worker = EngineWorker(
            mode=mode,
            secret_buf=self._secret_buf,
            pdf_path=self._book_path,
            pdf_sha256=self._pdf_sha256(self._book_path),
            runs_root=RUNS_DIR,
            converter_loader=load_md_to_pdf_converter,
            delay_seconds=float(self.delay_spin.value()),
            test_single_page=self.test_only_cb.isChecked(),
            model_name=self.model_combo.currentText().strip() or DEFAULT_MODEL,
            thinking_level=self.thinking_combo.currentText() or None,
            media_resolution=self.media_res_combo.currentData() or DEFAULT_MEDIA_RESOLUTION,
            input_cost_per_1m=self.in_rate_spin.value(),
            output_cost_per_1m=self.out_rate_spin.value(),
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.telemetry_updated.connect(self._on_telemetry)
        self._worker.finished_ok.connect(self._on_finished_ok)
        self._worker.cancelled.connect(self._on_cancelled)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._on_worker_done)
        self._refresh_controls(busy=True)
        self._worker.start()

    def _on_reexport_clicked(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        if self._engine_mode != "v2" or not self._book_valid or self._v2_extracted_count <= 0:
            return
        self._start_v2_worker("reexport")

    def _on_process_or_stop(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.request_cancel()
            self.process_btn.setEnabled(False)
            self.prog_status.setText("Stopping after current request...")
            return

        if not self._book_path or not self._book_valid:
            self.banner.show_message("error", "Select a readable, unencrypted PDF first.")
            return

        if self._engine_mode == "v2":
            self._start_v2_worker("full")
            return

        prompt_text = self.prompt_edit.toPlainText().strip()
        if not prompt_text:
            self.banner.show_message("error", "The study guide prompt cannot be empty.")
            return

        if self._prompt_dirty:
            PROMPT_FILE.write_text(self.prompt_edit.toPlainText(), encoding="utf-8")
            self._set_prompt_dirty(False)

        out_md, out_pdf, prog_path = self._paths_for_book(self._book_path)

        self.banner.setVisible(False)
        self.prog_status.setText("Checking saved progress...")

        self._worker = StudyGuideWorker(
            secret_buf=self._secret_buf,
            pdf_path=self._book_path,
            prompt_text=prompt_text,
            output_md_path=out_md,
            output_pdf_path=out_pdf,
            progress_path=prog_path,
            pages_per_chunk=self.chunk_spin.value(),
            delay_seconds=float(self.delay_spin.value()),
            test_first_chunk_only=self.test_only_cb.isChecked(),
            model_name=self.model_combo.currentText().strip() or DEFAULT_MODEL,
            thinking_level=self.thinking_combo.currentText() or None,
            media_resolution=self.media_res_combo.currentData() or DEFAULT_MEDIA_RESOLUTION,
            input_cost_per_1m=self.in_rate_spin.value(),
            output_cost_per_1m=self.out_rate_spin.value(),
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.telemetry_updated.connect(self._on_telemetry)
        self._worker.finished_ok.connect(self._on_finished_ok)
        self._worker.cancelled.connect(self._on_cancelled)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._on_worker_done)
        self._refresh_controls(busy=True)
        self._worker.start()

    def _on_progress(
        self, pct: int, _done: int, _total: int, _c: int, _tc: int, msg: str
    ) -> None:
        self.progress_bar.setValue(pct)
        self.prog_status.setText(f"{msg}  •  {pct}%")
        self.title_bar.set_pill(f"Processing {pct}%", True)

    def _on_telemetry(self, telemetry: dict[str, Any]) -> None:
        self._current_state = telemetry["state"]
        if "chunk_input_tokens" in telemetry:
            self._last_chunk_telemetry = telemetry
        if self._engine_mode == "v2":
            self._v2_extracted_count = int(self._current_state.get("v2_extracted_count", 0))
            self._v2_pending_count = int(self._current_state.get("v2_pending_count", 0))
            self._v2_pill_override = self._current_state.get("v2_pill_override")
        sec = str(self._current_state.get("current_section", "") or "").strip()
        if sec:
            self.prog_status.setToolTip(f"Active section: {sec}")
        self.usage_card.update_view(
            self._current_state,
            self._book_pages,
            last_chunk_telemetry=self._last_chunk_telemetry,
            free_tier_rates=self._free_tier_rates(),
            pill_override=self._v2_pill_override if self._engine_mode == "v2" else None,
        )

    def _on_finished_ok(
        self,
        result_path: str,
        md_path: str,
        total_pages: int,
        converted_to_pdf: bool,
        skipped: bool,
        notice: str,
    ) -> None:
        res = Path(result_path)
        self._result_path = res if res.is_file() else Path(md_path)
        if self._engine_mode == "v2" and self._v2_run_dir is None and res.parent.name == "output":
            self._v2_run_dir = res.parent.parent
        self._book_pages = total_pages
        self.progress_bar.setValue(100)

        if skipped:
            pill_lbl = (
                "Re-exported"
                if self._engine_mode == "v2" and self._v2_extracted_count < total_pages
                else "Up to date"
            )
        elif self._engine_mode == "v2" and self._v2_extracted_count < total_pages:
            pill_lbl = f"{self._v2_extracted_count}/{total_pages} extracted"
        else:
            pill_lbl = "Complete"
        self.title_bar.set_pill(pill_lbl, True)

        if skipped and converted_to_pdf:
            short = (
                f"Re-exported PDF ({self._v2_extracted_count}/{total_pages} p.) — 0 tokens spent"
                if self._engine_mode == "v2" and self._v2_extracted_count < total_pages
                else f"Already complete ({total_pages}/{total_pages} p.) — 0 tokens spent"
            )
            self.banner.show_message(
                "success",
                short,
                notice or f"Output ready: {res}",
                res,
            )
        elif skipped:
            short = (
                f"Re-exported Markdown ({self._v2_extracted_count}/{total_pages} p.) — 0 tokens spent"
                if self._engine_mode == "v2" and self._v2_extracted_count < total_pages
                else f"Already complete ({total_pages}/{total_pages} p.) — 0 tokens spent"
            )
            self.banner.show_message(
                "success",
                short,
                notice or f"Markdown ready: {md_path}",
                Path(md_path),
            )
        elif converted_to_pdf:
            detail = f"Study guide PDF: {res}\nSource Markdown: {md_path}"
            if notice:
                detail = f"{notice}\n\n{detail}"
            self.banner.show_message(
                "success",
                f"Saved {res.name}",
                detail,
                res,
            )
        else:
            self.banner.show_message(
                "warning",
                f"Saved {Path(md_path).name} (PDF conversion skipped)",
                f"{notice}\n\nClick OPEN RESULT to inspect the Markdown file.",
                Path(md_path),
            )

    def _on_cancelled(self, partial_md: str) -> None:
        self.title_bar.set_pill("Stopped", False)
        self.prog_status.setText("Stopped — progress saved safely")
        target = Path(partial_md) if partial_md else None
        if target and target.is_file():
            self._result_path = target
            label = (
                f"Stopped safely — {self._v2_extracted_count} pages saved in state.db"
                if self._engine_mode == "v2"
                else f"Stopped safely — progress saved up to page {self._current_state['last_processed_page']}"
            )
            self.banner.show_message(
                "warning",
                label,
                f"Current Markdown: {target}\nRe-run anytime to resume without repeating pages.",
                target,
            )
        else:
            self.banner.show_message("warning", "Processing cancelled.")

    def _on_failed(self, error_msg: str) -> None:
        self.title_bar.set_pill("Error", False)
        first = error_msg.splitlines()[0] if error_msg else "Processing failed."
        short = first if len(first) <= 64 else first[:61] + "…"
        self.banner.show_message("error", short, error_msg)

    def _on_worker_done(self) -> None:
        self._worker = None
        self._refresh_controls(busy=False)

    def _refresh_controls(self, busy: bool = False) -> None:
        is_v2 = self._engine_mode == "v2"
        self.title_bar.set_mode_enabled(not busy)
        self.drop_zone.setEnabled(not busy)
        self.book_edit.setEnabled(not busy)
        self.browse_book_btn.setEnabled(not busy)
        self.lbl_chunk.setEnabled((not busy) and (not is_v2))
        self.chunk_spin.setEnabled((not busy) and (not is_v2))
        self.chunk_spin.setToolTip(
            "Engine v2 always extracts 1 PDF page per request"
            if is_v2
            else "Number of PDF pages per Gemini request"
        )
        self.delay_spin.setEnabled(not busy)
        self.delay_spin.setToolTip(
            "Seconds to wait between Gemini page requests"
            if is_v2
            else "Seconds to wait between Gemini chunk requests"
        )
        self.model_combo.setEnabled(not busy)
        self.thinking_combo.setEnabled(
            (not busy) and self.thinking_combo.currentText() != "off"
        )
        self.media_res_combo.setEnabled(not busy)
        self.in_rate_spin.setEnabled(not busy)
        self.out_rate_spin.setEnabled(not busy)
        self.test_only_cb.setEnabled(not busy)
        self.test_only_cb.setText(
            "Test next single page only" if is_v2 else "Test first chunk only"
        )
        self.fuse_btn.setEnabled(not busy)
        self.prompt_cap_lbl.setText(
            "STUDY GUIDE PROMPT (V2 FIXED SCHEMA)" if is_v2 else "STUDY GUIDE PROMPT"
        )
        prompt_locked = busy or is_v2
        self.prompt_edit.setReadOnly(prompt_locked)
        self.prompt_edit.setCursorWidth(0 if prompt_locked else 1)
        self.prompt_edit.setProperty("locked", prompt_locked)
        self.prompt_edit.style().unpolish(self.prompt_edit)
        self.prompt_edit.style().polish(self.prompt_edit)
        self.prompt_frame.setProperty("locked", prompt_locked)
        if prompt_locked:
            self.prompt_frame.setProperty("focused", False)
        self.prompt_frame.style().unpolish(self.prompt_frame)
        self.prompt_frame.style().polish(self.prompt_frame)
        self.load_prompt_btn.setEnabled(not prompt_locked)
        self.reset_prompt_btn.setEnabled(not prompt_locked)
        self.save_prompt_btn.setEnabled(not prompt_locked)
        self.usage_card.set_controls_enabled(
            not busy
            and self._book_path is not None
            and ((not is_v2) or self._v2_run_dir is not None)
        )
        self.reexport_btn.setVisible(is_v2)
        self.reexport_btn.setEnabled(
            is_v2 and (not busy) and self._book_valid and self._v2_extracted_count > 0
        )

        if busy:
            self.process_btn.setObjectName("stopBtn")
            self.process_btn.setIcon(make_stop_icon("#DC2626"))
            self.process_btn.setText("  STOP")
            self.process_btn.setEnabled(True)
        else:
            self.process_btn.setObjectName("primaryBtn")
            self.process_btn.setIcon(make_play_icon("#FFFFFF"))
            self.process_btn.setText("  PROCESS BOOK")
            self.process_btn.setEnabled(self._book_valid)

        self.process_btn.style().unpolish(self.process_btn)
        self.process_btn.style().polish(self.process_btn)

        has_result = self._result_path is not None and self._result_path.is_file()
        self.open_result_btn.setEnabled(has_result and not busy)

    def _open_result(self) -> None:
        if self._result_path is not None and self._result_path.is_file():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._result_path)))

    def _open_output_folder(self) -> None:
        if self._engine_mode == "v2":
            target = (
                (self._v2_run_dir / "output")
                if self._v2_run_dir and (self._v2_run_dir / "output").is_dir()
                else (self._v2_run_dir if self._v2_run_dir else RUNS_DIR)
            )
            target.mkdir(parents=True, exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))
            return
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(OUTPUT_DIR)))

    def _on_lock_clicked(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            reply = QMessageBox.question(
                self,
                "Lock Workspace",
                "Stop processing and wipe the API key from memory?",
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
            self._worker.request_cancel()
            self._worker.wait(5000)

        self._secret_buf.clear()
        self.lock_requested.emit()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.request_cancel()
            self._worker.wait(5000)
        self._secret_buf.clear()
        event.accept()


# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------


def main() -> None:
    ensure_workspace_dirs()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(True)

    font = QFont()
    font.setFamilies(["Inter", "Segoe UI", "Ubuntu", "Noto Sans", "Helvetica Neue", "Sans Serif"])
    font.setPixelSize(13)
    app.setFont(font)

    secret_buf = SecretKeyBuffer()
    app.aboutToQuit.connect(secret_buf.clear)

    app_icon = make_app_icon(32)
    gate = ApiKeyGateWindow(secret_buf, app_icon)
    workspace = StudyGuideWindow(secret_buf, app_icon)

    def _show_workspace() -> None:
        gate.hide()
        workspace.show()
        workspace.raise_()
        workspace.activateWindow()

    def _lock_to_gate() -> None:
        workspace.hide()
        gate.prepare_fresh()
        gate.show()
        gate.raise_()
        gate.activateWindow()

    gate.unlocked.connect(_show_workspace)
    workspace.lock_requested.connect(_lock_to_gate)

    gate.prepare_fresh()
    gate.show()
    exit_code = app.exec()
    secret_buf.clear()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()