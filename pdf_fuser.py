import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from PySide6.QtCore import (
    QEvent,
    QPoint,
    QRectF,
    QSize,
    QStandardPaths,
    Qt,
    QThread,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QFont,
    QFontMetrics,
    QIcon,
    QKeyEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizeGrip,
    QStackedWidget,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QVBoxLayout,
    QWidget,
)

# Set to False if your Linux/WSLg window manager draws dark corners around translucent windows.
USE_TRANSLUCENT_FRAME = True
SHADOW_MARGIN = 16 if USE_TRANSLUCENT_FRAME else 0

ROLE_PATH = Qt.ItemDataRole.UserRole
ROLE_PAGES = Qt.ItemDataRole.UserRole + 1
ROLE_SIZE = Qt.ItemDataRole.UserRole + 2
ROLE_ENCRYPTED = Qt.ItemDataRole.UserRole + 3
ROLE_ERROR = Qt.ItemDataRole.UserRole + 4


# ---------------------------------------------------------------------------
# Helpers & Vector Icons
# ---------------------------------------------------------------------------


def default_downloads_dir() -> Path:
    loc = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
    return Path(loc) if loc else Path.home() / "Downloads"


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
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            return -1, size_bytes, True, False
        return len(reader.pages), size_bytes, False, False
    except Exception:
        return -1, size_bytes, False, True


def build_output_path(raw_target: str, input_paths: list[Path]) -> Path:
    cleaned = raw_target.strip().strip('"')
    target = Path(cleaned).expanduser() if cleaned else default_downloads_dir()

    if target.suffix.lower() == ".pdf" and not target.is_dir():
        target.parent.mkdir(parents=True, exist_ok=True)
        resolved_inputs = {p.resolve() for p in input_paths}
        if target.resolve() in resolved_inputs:
            raise ValueError("Output file cannot overwrite one of the input PDFs.")
        return target

    target.mkdir(parents=True, exist_ok=True)
    if not target.is_dir():
        raise ValueError("Output path must be a folder or a .pdf file path.")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    candidate = target / f"fused_{stamp}.pdf"
    counter = 1
    while candidate.exists():
        candidate = target / f"fused_{stamp}_{counter}.pdf"
        counter += 1
    return candidate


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

    # Rounded cobalt badge
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#3B82F6"))
    grad.setColorAt(1.0, QColor("#1D4ED8"))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(grad)
    p.drawRoundedRect(QRectF(1 * s, 1 * s, 30 * s, 30 * s), 8 * s, 8 * s)

    # Back sheet
    p.setBrush(QColor(255, 255, 255, 160))
    p.drawRoundedRect(QRectF(7.5 * s, 6.5 * s, 11.5 * s, 15 * s), 2.5 * s, 2.5 * s)

    # Front merged sheet
    p.setBrush(QColor("#FFFFFF"))
    p.drawRoundedRect(QRectF(13 * s, 10.5 * s, 11.5 * s, 15 * s), 2.5 * s, 2.5 * s)

    # Accent lines on front sheet
    pen = QPen(QColor("#2563EB"), 1.9 * s, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawLine(QRectF(16 * s, 15.8 * s, 5.5 * s, 0).topLeft(), QRectF(16 * s, 15.8 * s, 5.5 * s, 0).topRight())
    p.drawLine(QRectF(16 * s, 19.6 * s, 3.8 * s, 0).topLeft(), QRectF(16 * s, 19.6 * s, 3.8 * s, 0).topRight())

    p.end()
    return QIcon(pix)


def make_minimize_icon(color: str = "#475569") -> QIcon:
    pix, p = _new_canvas(16)
    pen = QPen(QColor(color), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawLine(4, 11, 12, 11)
    p.end()
    return QIcon(pix)


def make_close_icon(color: str = "#475569") -> QIcon:
    pix, p = _new_canvas(16)
    pen = QPen(QColor(color), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawLine(4, 4, 12, 12)
    p.drawLine(12, 4, 4, 12)
    p.end()
    return QIcon(pix)


def make_output_icon(color: str = "#2563EB") -> QIcon:
    pix, p = _new_canvas(20)
    pen = QPen(QColor(color), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    # Down arrow into subtle tray
    p.drawLine(10, 3, 10, 12)
    p.drawLine(6.2, 8.8, 10, 12.6)
    p.drawLine(13.8, 8.8, 10, 12.6)
    path = QPainterPath()
    path.moveTo(4, 13.5)
    path.lineTo(4, 15.8)
    path.quadTo(4, 17, 5.2, 17)
    path.lineTo(14.8, 17)
    path.quadTo(16, 17, 16, 15.8)
    path.lineTo(16, 13.5)
    p.drawPath(path)
    p.end()
    return QIcon(pix)


def make_trash_icon(color: str = "#475569") -> QIcon:
    pix, p = _new_canvas(18)
    pen = QPen(QColor(color), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.drawLine(3.5, 5, 14.5, 5)
    p.drawRoundedRect(QRectF(6.5, 2.8, 5, 2.2), 1, 1)
    p.drawRoundedRect(QRectF(5, 5, 8, 10.2), 1.5, 1.5)
    p.drawLine(7.8, 7.8, 7.8, 12.6)
    p.drawLine(10.2, 7.8, 10.2, 12.6)
    p.end()
    return QIcon(pix)


def make_merge_icon(color: str = "#FFFFFF") -> QIcon:
    pix, p = _new_canvas(18)
    pen = QPen(QColor(color), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    # Two inputs merging cleanly into one output
    left = QPainterPath()
    left.moveTo(3, 4.5)
    left.cubicTo(7.5, 4.5, 7.5, 9, 11.5, 9)
    left.lineTo(15, 9)
    p.drawPath(left)

    right = QPainterPath()
    right.moveTo(3, 13.5)
    right.cubicTo(7.5, 13.5, 7.5, 9, 11.5, 9)
    p.drawPath(right)

    p.drawLine(12.2, 6.2, 15.2, 9)
    p.drawLine(12.2, 11.8, 15.2, 9)
    p.end()
    return QIcon(pix)


def make_check_icon(color: str = "#059669") -> QIcon:
    pix, p = _new_canvas(18)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(QRectF(1.5, 1.5, 15, 15))
    pen = QPen(QColor("#FFFFFF"), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.drawLine(5.4, 9.2, 8.0, 11.8)
    p.drawLine(8.0, 11.8, 12.8, 6.4)
    p.end()
    return QIcon(pix)


def make_alert_icon(color: str = "#DC2626") -> QIcon:
    pix, p = _new_canvas(18)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(QRectF(1.5, 1.5, 15, 15))
    pen = QPen(QColor("#FFFFFF"), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawLine(9, 5.2, 9, 9.6)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#FFFFFF"))
    p.drawEllipse(QRectF(8.0, 11.6, 2.0, 2.0))
    p.end()
    return QIcon(pix)


def make_upload_hero_pixmap() -> QPixmap:
    pix, p = _new_canvas(76)

    # Outer soft halo
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#DBEAFE"))
    p.drawEllipse(QRectF(4, 4, 68, 68))

    # Inner circle
    p.setBrush(QColor("#EFF6FF"))
    p.drawEllipse(QRectF(12, 12, 52, 52))

    # Back document
    p.setPen(QPen(QColor("#93C5FD"), 1.6))
    p.setBrush(QColor("#FFFFFF"))
    p.drawRoundedRect(QRectF(23, 21, 22, 29), 4, 4)

    # Front document
    p.setPen(QPen(QColor("#2563EB"), 1.8))
    p.setBrush(QColor("#FFFFFF"))
    p.drawRoundedRect(QRectF(30, 26, 22, 29), 4, 4)

    # Document lines
    line_pen = QPen(QColor("#93C5FD"), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(line_pen)
    p.drawLine(35, 36, 47, 36)
    p.drawLine(35, 41, 47, 41)
    p.drawLine(35, 46, 43, 46)

    # Floating '+' badge
    p.setPen(QPen(QColor("#FFFFFF"), 2.0))
    p.setBrush(QColor("#2563EB"))
    p.drawEllipse(QRectF(44, 18, 18, 18))

    plus_pen = QPen(QColor("#FFFFFF"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    p.setPen(plus_pen)
    p.drawLine(53, 23.2, 53, 30.8)
    p.drawLine(49.2, 27, 56.8, 27)

    p.end()
    return pix


# ---------------------------------------------------------------------------
# Background Merge Worker
# ---------------------------------------------------------------------------


class FuseWorker(QThread):
    progress = Signal(int, int, str)
    finished_ok = Signal(str, int, int)  # (output_path, file_count, total_pages)
    failed = Signal(str)

    def __init__(self, input_paths: list[Path], output_path: Path):
        super().__init__()
        self.input_paths = input_paths
        self.output_path = output_path

    def run(self) -> None:
        writer = PdfWriter()
        tmp_path: Path | None = None
        total = len(self.input_paths)
        try:
            for idx, pdf in enumerate(self.input_paths, start=1):
                if not pdf.is_file():
                    raise FileNotFoundError(f"File not found: {pdf.name}")
                self.progress.emit(idx, total, pdf.name)
                writer.append(str(pdf))

            total_pages = len(writer.pages)
            fd, raw_tmp = tempfile.mkstemp(dir=self.output_path.parent, suffix=".tmp")
            tmp_path = Path(raw_tmp)
            with os.fdopen(fd, "wb") as handle:
                writer.write(handle)

            os.replace(tmp_path, self.output_path)
            tmp_path = None
            self.finished_ok.emit(str(self.output_path), total, total_pages)
        except Exception as exc:
            if tmp_path is not None and tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
            self.failed.emit(str(exc))
        finally:
            writer.close()


# ---------------------------------------------------------------------------
# Custom Title Bar
# ---------------------------------------------------------------------------


class TitleBar(QFrame):
    def __init__(self, window: QWidget, app_name: str, icon: QIcon):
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

        self.count_pill = QLabel("Ready")
        self.count_pill.setObjectName("headerPill")
        self.count_pill.setProperty("active", False)
        layout.addWidget(self.count_pill)

        layout.addStretch(1)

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
        self._close_icon_normal = make_close_icon("#475569")
        self._close_icon_hover = make_close_icon("#DC2626")
        self._close_btn.setIcon(self._close_icon_normal)
        self._close_btn.setIconSize(QSize(14, 14))
        self._close_btn.setFixedSize(32, 32)
        self._close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close_btn.setToolTip("Close")
        self._close_btn.installEventFilter(self)
        self._close_btn.clicked.connect(self._window.close)
        layout.addWidget(self._close_btn)

    def set_summary(self, count: int, total_pages: int, has_unknown: bool) -> None:
        if count == 0:
            self.count_pill.setText("Ready")
            active = False
        else:
            file_word = "file" if count == 1 else "files"
            if total_pages > 0:
                plus = "+" if has_unknown else ""
                page_word = "page" if total_pages == 1 and not has_unknown else "pages"
                self.count_pill.setText(f"{count} {file_word}  •  {total_pages}{plus} {page_word}")
            else:
                self.count_pill.setText(f"{count} {file_word}")
            active = True

        self.count_pill.setProperty("active", active)
        self.count_pill.style().unpolish(self.count_pill)
        self.count_pill.style().polish(self.count_pill)

    def eventFilter(self, obj, event) -> bool:
        if obj is self._close_btn:
            if event.type() == QEvent.Type.Enter:
                self._close_btn.setIcon(self._close_icon_hover)
            elif event.type() == QEvent.Type.Leave:
                self._close_btn.setIcon(self._close_icon_normal)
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


# ---------------------------------------------------------------------------
# Card-Rendered Ordered File List (Delegate avoids drag-and-drop widget bugs)
# ---------------------------------------------------------------------------


def remove_button_rect_for(item_rect: QRectF) -> QRectF:
    card = item_rect.adjusted(2, 3, -2, -3)
    return QRectF(card.right() - 36, card.center().y() - 13, 26, 26)


class FileCardDelegate(QStyledItemDelegate):
    def __init__(self, list_widget: "OrderedFileList"):
        super().__init__(list_widget)
        self._list = list_widget

    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:
        return QSize(option.rect.width(), 60)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        row = index.row()
        path = Path(index.data(ROLE_PATH))
        pages = index.data(ROLE_PAGES)
        size_bytes = index.data(ROLE_SIZE)
        is_encrypted = bool(index.data(ROLE_ENCRYPTED))
        read_error = bool(index.data(ROLE_ERROR))

        hovered = row == self._list.hovered_row
        remove_hovered = row == self._list.hovered_remove_row
        selected = bool(option.state & QStyleOptionViewItem.StateFlag.State_Selected) if hasattr(QStyleOptionViewItem, "StateFlag") else False
        # PySide6 stores state flags on QStyle.StateFlag
        if not selected:
            from PySide6.QtWidgets import QStyle
            selected = bool(option.state & QStyle.StateFlag.State_Selected)

        card = QRectF(option.rect).adjusted(2, 3, -2, -3)

        # Card surface
        if selected:
            bg = QColor("#EFF6FF")
            border = QColor("#93C5FD")
        elif hovered:
            bg = QColor("#F8FAFC")
            border = QColor("#CBD5E1")
        else:
            bg = QColor("#FFFFFF")
            border = QColor("#E2E8F0")

        painter.setPen(QPen(border, 1.0))
        painter.setBrush(bg)
        painter.drawRoundedRect(card, 11, 11)

        # Drag handle (6 dots)
        dot_color = QColor("#64748B") if hovered or selected else QColor("#CBD5E1")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(dot_color)
        gx = card.left() + 12
        gy = card.center().y() - 6
        for c in range(2):
            for r in range(3):
                painter.drawEllipse(QRectF(gx + c * 4.5, gy + r * 4.8, 2.4, 2.4))

        # Order badge pill
        badge = QRectF(card.left() + 28, card.center().y() - 12, 24, 24)
        painter.setPen(QPen(QColor("#BFDBFE"), 1.0))
        painter.setBrush(QColor("#DBEAFE") if selected else QColor("#EFF6FF"))
        painter.drawRoundedRect(badge, 7, 7)

        num_font = QFont(option.font)
        num_font.setPixelSize(11)
        num_font.setWeight(QFont.Weight.Bold)
        painter.setFont(num_font)
        painter.setPen(QColor("#1D4ED8"))
        painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, str(row + 1))

        # Mini PDF glyph
        pdf_rect = QRectF(card.left() + 62, card.center().y() - 14, 24, 28)
        painter.setPen(QPen(QColor("#FECACA") if not read_error else QColor("#FDE68A"), 1.0))
        painter.setBrush(QColor("#FEF2F2") if not read_error else QColor("#FFFBEB"))
        painter.drawRoundedRect(pdf_rect, 4, 4)

        tag_font = QFont(option.font)
        tag_font.setPixelSize(7)
        tag_font.setWeight(QFont.Weight.Bold)
        painter.setFont(tag_font)
        painter.setPen(QColor("#DC2626") if not read_error else QColor("#B45309"))
        painter.drawText(pdf_rect, Qt.AlignmentFlag.AlignCenter, "ERR" if read_error else "PDF")

        # Remove button
        rem_rect = remove_button_rect_for(QRectF(option.rect))
        if remove_hovered:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#FEE2E2"))
            painter.drawEllipse(rem_rect)
            x_color = QColor("#DC2626")
        else:
            x_color = QColor("#94A3B8") if hovered or selected else QColor("#CBD5E1")

        x_pen = QPen(x_color, 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(x_pen)
        cx, cy = rem_rect.center().x(), rem_rect.center().y()
        painter.drawLine(QPoint(int(cx - 4), int(cy - 4)), QPoint(int(cx + 4), int(cy + 4)))
        painter.drawLine(QPoint(int(cx + 4), int(cy - 4)), QPoint(int(cx - 4), int(cy + 4)))

        # Filename & metadata
        text_left = card.left() + 97
        text_width = max(40, int(rem_rect.left() - 10 - text_left))

        name_font = QFont(option.font)
        name_font.setPixelSize(13)
        name_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(name_font)
        painter.setPen(QColor("#0F172A"))
        elided_name = QFontMetrics(name_font).elidedText(path.name, Qt.TextElideMode.ElideMiddle, text_width)
        painter.drawText(
            QRectF(text_left, card.top() + 8, text_width, 20),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            elided_name,
        )

        # Metadata subtitle
        parts: list[str] = []
        if is_encrypted:
            parts.append("Encrypted")
        elif read_error:
            parts.append("Unreadable")
        elif pages >= 0:
            parts.append(f"{pages} {'page' if pages == 1 else 'pages'}")
        if size_bytes > 0:
            parts.append(human_size(size_bytes))
        meta = "  •  ".join(parts) if parts else str(path.parent)

        meta_font = QFont(option.font)
        meta_font.setPixelSize(11)
        painter.setFont(meta_font)
        painter.setPen(QColor("#DC2626") if read_error else QColor("#64748B"))
        elided_meta = QFontMetrics(meta_font).elidedText(meta, Qt.TextElideMode.ElideRight, text_width)
        painter.drawText(
            QRectF(text_left, card.top() + 28, text_width, 16),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            elided_meta,
        )

        painter.restore()


class OrderedFileList(QListWidget):
    files_dropped = Signal(list)
    state_changed = Signal()
    drag_state = Signal(bool)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("fileList")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        self.setDragDropOverwriteMode(False)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setItemDelegate(FileCardDelegate(self))

        self.hovered_row = -1
        self.hovered_remove_row = -1

    def add_files(self, paths: list[Path]) -> None:
        for path in paths:
            pages, size_bytes, is_encrypted, read_error = inspect_pdf(path)
            item = QListWidgetItem()
            item.setFlags(
                Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsDragEnabled
            )
            item.setData(ROLE_PATH, str(path))
            item.setData(ROLE_PAGES, pages)
            item.setData(ROLE_SIZE, size_bytes)
            item.setData(ROLE_ENCRYPTED, is_encrypted)
            item.setData(ROLE_ERROR, read_error)
            item.setToolTip(str(path))
            self.addItem(item)
        self.state_changed.emit()

    def get_paths(self) -> list[Path]:
        return [Path(self.item(i).data(ROLE_PATH)) for i in range(self.count())]

    def summary(self) -> tuple[int, int, bool]:
        count = self.count()
        total_pages = 0
        has_unknown = False
        for i in range(count):
            pages = self.item(i).data(ROLE_PAGES)
            if isinstance(pages, int) and pages >= 0:
                total_pages += pages
            else:
                has_unknown = True
        return count, total_pages, has_unknown

    def remove_row(self, row: int) -> None:
        if 0 <= row < self.count():
            self.takeItem(row)
            self.hovered_remove_row = -1
            self.hovered_row = -1
            self.viewport().update()
            self.state_changed.emit()

    def remove_selected(self) -> None:
        rows = sorted((self.row(it) for it in self.selectedItems()), reverse=True)
        for row in rows:
            self.takeItem(row)
        if rows:
            self.hovered_remove_row = -1
            self.viewport().update()
            self.state_changed.emit()

    def clear_all(self) -> None:
        self.clear()
        self.hovered_row = -1
        self.hovered_remove_row = -1
        self.state_changed.emit()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        idx = self.indexAt(pos.toPoint())
        new_row = idx.row() if idx.isValid() else -1
        new_rem = -1
        if idx.isValid():
            rect = QRectF(self.visualRect(idx))
            if remove_button_rect_for(rect).contains(pos):
                new_rem = new_row

        if new_row != self.hovered_row or new_rem != self.hovered_remove_row:
            self.hovered_row = new_row
            self.hovered_remove_row = new_rem
            self.setCursor(
                Qt.CursorShape.PointingHandCursor
                if new_rem != -1
                else (Qt.CursorShape.OpenHandCursor if new_row != -1 else Qt.CursorShape.ArrowCursor)
            )
            self.viewport().update()

        super().mouseMoveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            idx = self.indexAt(pos.toPoint())
            if idx.isValid():
                rect = QRectF(self.visualRect(idx))
                if remove_button_rect_for(rect).contains(pos):
                    self.remove_row(idx.row())
                    event.accept()
                    return
        super().mousePressEvent(event)

    def leaveEvent(self, event) -> None:
        self.hovered_row = -1
        self.hovered_remove_row = -1
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.viewport().update()
        super().leaveEvent(event)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.remove_selected()
            event.accept()
            return
        super().keyPressEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.drag_state.emit(True)
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.drag_state.emit(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self.drag_state.emit(False)
        if event.mimeData().hasUrls():
            paths = [Path(u.toLocalFile()) for u in event.mimeData().urls() if u.isLocalFile()]
            event.acceptProposedAction()
            self.files_dropped.emit(paths)
        else:
            super().dropEvent(event)
            QTimer.singleShot(0, self.viewport().update)
            QTimer.singleShot(0, self.state_changed.emit)


# ---------------------------------------------------------------------------
# Smooth Custom-Painted Dashed Drop Zone
# ---------------------------------------------------------------------------


class DropZone(QWidget):
    files_dropped = Signal(list)
    select_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._dragging = False
        self._hovered = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 14, 16, 14)

        self.stack = QStackedWidget()
        outer.addWidget(self.stack)

        # Page 0: Empty hero prompt matching wireframe
        self.empty_page = QWidget()
        self.empty_page.setCursor(Qt.CursorShape.PointingHandCursor)
        empty_layout = QVBoxLayout(self.empty_page)
        empty_layout.setContentsMargins(20, 20, 20, 20)
        empty_layout.setSpacing(10)
        empty_layout.addStretch(1)

        hero_icon = QLabel()
        hero_icon.setPixmap(make_upload_hero_pixmap())
        hero_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero_icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        empty_layout.addWidget(hero_icon)

        title = QLabel("Drop PDFs here")
        title.setObjectName("dropTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        empty_layout.addWidget(title)

        subtitle = QLabel("Files merge top to bottom in the order you add them")
        subtitle.setObjectName("dropSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        empty_layout.addWidget(subtitle)

        empty_layout.addSpacing(4)

        btn_wrap = QHBoxLayout()
        btn_wrap.addStretch()
        select_pill = QPushButton("Select Files  +")
        select_pill.setObjectName("selectPillBtn")
        select_pill.setCursor(Qt.CursorShape.PointingHandCursor)
        select_pill.setFixedHeight(36)
        select_pill.clicked.connect(self.select_requested.emit)
        btn_wrap.addWidget(select_pill)
        btn_wrap.addStretch()
        empty_layout.addLayout(btn_wrap)

        empty_layout.addStretch(1)
        self.stack.addWidget(self.empty_page)

        # Page 1: Populated ordered card list
        list_page = QWidget()
        list_layout = QVBoxLayout(list_page)
        list_layout.setContentsMargins(0, 0, 0, 0)
        list_layout.setSpacing(8)

        header = QHBoxLayout()
        header.setContentsMargins(4, 2, 4, 0)

        self.list_caption = QLabel("MERGE ORDER")
        self.list_caption.setObjectName("sectionCaption")
        header.addWidget(self.list_caption)

        header.addStretch(1)

        drag_hint = QLabel("Drag to reorder")
        drag_hint.setObjectName("microHint")
        header.addWidget(drag_hint)

        add_more_btn = QPushButton("+ Add PDFs")
        add_more_btn.setObjectName("addMoreBtn")
        add_more_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_more_btn.clicked.connect(self.select_requested.emit)
        header.addWidget(add_more_btn)

        list_layout.addLayout(header)

        self.file_list = OrderedFileList()
        self.file_list.files_dropped.connect(self.files_dropped.emit)
        self.file_list.state_changed.connect(self._on_state_changed)
        self.file_list.drag_state.connect(self.set_dragging)
        list_layout.addWidget(self.file_list, 1)

        self.stack.addWidget(list_page)

    def _on_state_changed(self) -> None:
        count = self.file_list.count()
        self.stack.setCurrentIndex(1 if count > 0 else 0)
        self.list_caption.setText(f"MERGE ORDER  •  {count}")
        self.update()

    def set_dragging(self, active: bool) -> None:
        if self._dragging != active:
            self._dragging = active
            self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        populated = self.file_list.count() > 0

        if self._dragging:
            fill = QColor("#E0EEFF")
            stroke = QColor("#2563EB")
            width = 2.4
            dashes = [8, 5]
        elif self._hovered and not populated:
            fill = QColor("#EFF6FF")
            stroke = QColor("#2563EB")
            width = 2.0
            dashes = [8, 5]
        elif populated:
            fill = QColor("#F8FAFC")
            stroke = QColor("#93C5FD")
            width = 1.6
            dashes = [7, 5]
        else:
            fill = QColor("#F8FBFF")
            stroke = QColor("#60A5FA")
            width = 2.0
            dashes = [8, 5]

        p.setBrush(fill)
        pen = QPen(stroke, width, Qt.PenStyle.CustomDashLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        pen.setDashPattern(dashes)
        p.setPen(pen)
        p.drawRoundedRect(rect, 22, 22)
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
            self.set_dragging(True)
        else:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.set_dragging(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self.set_dragging(False)
        if event.mimeData().hasUrls():
            paths = [Path(u.toLocalFile()) for u in event.mimeData().urls() if u.isLocalFile()]
            event.acceptProposedAction()
            self.files_dropped.emit(paths)
        else:
            event.ignore()


# ---------------------------------------------------------------------------
# Inline Toast Banner (Replaces jarring success/error popups)
# ---------------------------------------------------------------------------


class StatusBanner(QFrame):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("statusBanner")
        self.setProperty("kind", "success")
        self.setVisible(False)
        self._last_path: Path | None = None
        self._error_detail = ""

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 8, 8)
        layout.setSpacing(8)

        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(18, 18)
        layout.addWidget(self.icon_lbl)

        self.msg_lbl = QLabel()
        self.msg_lbl.setObjectName("bannerText")
        layout.addWidget(self.msg_lbl, 1)

        self.open_btn = QPushButton("Open")
        self.open_btn.setObjectName("bannerActionBtn")
        self.open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.open_btn.clicked.connect(self._open_file)
        layout.addWidget(self.open_btn)

        self.folder_btn = QPushButton("Folder")
        self.folder_btn.setObjectName("bannerActionBtn")
        self.folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.folder_btn.clicked.connect(self._open_folder)
        layout.addWidget(self.folder_btn)

        self.details_btn = QPushButton("Details")
        self.details_btn.setObjectName("bannerActionBtn")
        self.details_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.details_btn.clicked.connect(self._show_error_details)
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

    def show_success(self, path_str: str, file_count: int, total_pages: int) -> None:
        path = Path(path_str)
        self._last_path = path
        self._set_kind("success")
        self.icon_lbl.setPixmap(make_check_icon("#059669").pixmap(18, 18))
        pages_txt = f"{total_pages} {'page' if total_pages == 1 else 'pages'}"
        self.msg_lbl.setText(f"Saved {path.name}  •  {file_count} merged ({pages_txt})")
        self.msg_lbl.setToolTip(str(path))
        self.open_btn.setVisible(True)
        self.folder_btn.setVisible(True)
        self.details_btn.setVisible(False)
        self.setVisible(True)

    def show_error(self, message: str) -> None:
        self._last_path = None
        self._error_detail = message
        self._set_kind("error")
        self.icon_lbl.setPixmap(make_alert_icon("#DC2626").pixmap(18, 18))
        first_line = message.strip().splitlines()[0] if message.strip() else "Something went wrong."
        short = first_line if len(first_line) <= 58 else first_line[:55] + "…"
        self.msg_lbl.setText(short)
        self.msg_lbl.setToolTip(message)
        self.open_btn.setVisible(False)
        self.folder_btn.setVisible(False)
        self.details_btn.setVisible(True)
        self.setVisible(True)

    def _open_file(self) -> None:
        if self._last_path is not None and self._last_path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._last_path)))

    def _open_folder(self) -> None:
        if self._last_path is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._last_path.parent)))

    def _show_error_details(self) -> None:
        QMessageBox.critical(self.window(), "PDF Fuser — Error", self._error_detail)


# ---------------------------------------------------------------------------
# Main Window
# ---------------------------------------------------------------------------


class PdfFuserWindow(QWidget):
    APP_NAME = "PDF Fuser"

    def __init__(self):
        super().__init__()
        self._worker: FuseWorker | None = None
        icon = make_app_icon(32)

        self.setWindowTitle(self.APP_NAME)
        self.setWindowIcon(icon)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        if USE_TRANSLUCENT_FRAME:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.resize(560 + SHADOW_MARGIN * 2, 560 + SHADOW_MARGIN * 2)
        self.setMinimumSize(460 + SHADOW_MARGIN * 2, 470 + SHADOW_MARGIN * 2)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN)

        self.root = QFrame()
        self.root.setObjectName("rootFrame")
        outer.addWidget(self.root)

        root_layout = QVBoxLayout(self.root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Title bar
        self.title_bar = TitleBar(self, self.APP_NAME, icon)
        root_layout.addWidget(self.title_bar)

        # Body
        body = QVBoxLayout()
        body.setContentsMargins(22, 18, 22, 12)
        body.setSpacing(14)
        root_layout.addLayout(body, 1)

        # Hero dashed drop / select zone
        self.drop_zone = DropZone()
        self.drop_zone.select_requested.connect(self._select_files)
        self.drop_zone.files_dropped.connect(self._on_files_added)
        self.drop_zone.file_list.state_changed.connect(self._refresh_controls)
        body.addWidget(self.drop_zone, 1)

        # Inline status banner (hidden until needed)
        self.banner = StatusBanner()
        body.addWidget(self.banner)

        # Slim progress bar (hidden until fusing)
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("fuseProgress")
        self.progress_bar.setFixedHeight(5)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setVisible(False)
        body.addWidget(self.progress_bar)

        # Output location block
        out_block = QVBoxLayout()
        out_block.setSpacing(6)

        out_meta = QHBoxLayout()
        out_meta.setContentsMargins(4, 0, 4, 0)
        out_label = QLabel("OUTPUT LOCATION")
        out_label.setObjectName("sectionCaption")
        self.out_hint = QLabel("Auto-names as fused_YYYYMMDD_HHMMSS.pdf")
        self.out_hint.setObjectName("microHint")
        out_meta.addWidget(out_label)
        out_meta.addStretch(1)
        out_meta.addWidget(self.out_hint)
        out_block.addLayout(out_meta)

        self.out_frame = QFrame()
        self.out_frame.setObjectName("outputBar")
        self.out_frame.setProperty("focused", False)
        self.out_frame.setFixedHeight(44)
        out_layout = QHBoxLayout(self.out_frame)
        out_layout.setContentsMargins(0, 0, 6, 0)
        out_layout.setSpacing(0)

        self.browse_btn = QPushButton()
        self.browse_btn.setObjectName("outputBrowseBtn")
        self.browse_btn.setIcon(make_output_icon("#2563EB"))
        self.browse_btn.setIconSize(QSize(18, 18))
        self.browse_btn.setFixedSize(44, 42)
        self.browse_btn.setToolTip("Choose output folder")
        self.browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.browse_btn.clicked.connect(self._browse_output_folder)
        out_layout.addWidget(self.browse_btn)

        self.output_edit = QLineEdit(str(default_downloads_dir()))
        self.output_edit.setObjectName("outputEdit")
        self.output_edit.setPlaceholderText("Output path (defaults to Downloads)")
        self.output_edit.installEventFilter(self)
        self.output_edit.textChanged.connect(self._update_output_hint)
        out_layout.addWidget(self.output_edit, 1)

        out_block.addWidget(self.out_frame)
        body.addLayout(out_block)

        # Primary action buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(14)

        self.clear_btn = QPushButton("  CLEAR SELECTION")
        self.clear_btn.setObjectName("clearBtn")
        self.clear_btn.setIcon(make_trash_icon("#475569"))
        self.clear_btn.setIconSize(QSize(16, 16))
        self.clear_btn.setFixedHeight(52)
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.clicked.connect(self._clear_all)
        btn_row.addWidget(self.clear_btn, 5)

        self.fuse_btn = QPushButton("  FUSE")
        self.fuse_btn.setObjectName("fuseBtn")
        self.fuse_btn.setIcon(make_merge_icon("#FFFFFF"))
        self.fuse_btn.setIconSize(QSize(17, 17))
        self.fuse_btn.setFixedHeight(52)
        self.fuse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fuse_btn.clicked.connect(self._fuse_pdfs)
        btn_row.addWidget(self.fuse_btn, 6)

        body.addLayout(btn_row)

        # Corner resize grip
        grip_row = QHBoxLayout()
        grip_row.setContentsMargins(0, 0, 8, 6)
        grip_row.addStretch()
        grip = QSizeGrip(self)
        grip.setFixedSize(12, 12)
        grip_row.addWidget(grip)
        root_layout.addLayout(grip_row)

        self._apply_styles()
        self._refresh_controls()
        self._update_output_hint(self.output_edit.text())

    def paintEvent(self, event) -> None:
        if not USE_TRANSLUCENT_FRAME:
            super().paintEvent(event)
            return

        # Painted multi-layer ambient shadow avoids nested QGraphicsEffect bugs.
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        base = QRectF(self.root.geometry()).translated(0, 2)
        for spread, alpha in ((13, 6), (10, 9), (7, 12), (4, 15), (2, 18)):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(15, 23, 42, alpha))
            p.drawRoundedRect(base.adjusted(-spread, -spread, spread, spread), 18 + spread * 0.6, 18 + spread * 0.6)
        p.end()

    def eventFilter(self, obj, event) -> bool:
        if obj is self.output_edit:
            if event.type() == QEvent.Type.FocusIn:
                self._set_output_focused(True)
            elif event.type() == QEvent.Type.FocusOut:
                self._set_output_focused(False)
        return super().eventFilter(obj, event)

    def _set_output_focused(self, focused: bool) -> None:
        self.out_frame.setProperty("focused", focused)
        self.out_frame.style().unpolish(self.out_frame)
        self.out_frame.style().polish(self.out_frame)

    def _apply_styles(self) -> None:
        radius = "18px" if USE_TRANSLUCENT_FRAME else "0px"
        top_radius = "17px" if USE_TRANSLUCENT_FRAME else "0px"

        self.root.setStyleSheet(
            f"""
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
            #winCtrlBtn, #winCloseBtn {{
                background-color: transparent;
                border: none;
                border-radius: 8px;
            }}
            #winCtrlBtn:hover {{
                background-color: #F1F5F9;
            }}
            #winCloseBtn:hover {{
                background-color: #FEE2E2;
            }}
            #dropTitle {{
                font-size: 18px;
                font-weight: 700;
                color: #0F172A;
            }}
            #dropSubtitle {{
                font-size: 12px;
                color: #64748B;
            }}
            #selectPillBtn {{
                background-color: #FFFFFF;
                border: 1.5px solid #BFDBFE;
                border-radius: 18px;
                padding: 0 22px;
                color: #1D4ED8;
                font-size: 13px;
                font-weight: 600;
            }}
            #selectPillBtn:hover {{
                background-color: #2563EB;
                border-color: #2563EB;
                color: #FFFFFF;
            }}
            #sectionCaption {{
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 0.8px;
                color: #64748B;
            }}
            #microHint {{
                font-size: 11px;
                color: #94A3B8;
            }}
            #addMoreBtn {{
                background-color: #EFF6FF;
                border: 1px solid #BFDBFE;
                border-radius: 10px;
                padding: 3px 10px;
                margin-left: 8px;
                color: #1D4ED8;
                font-size: 11px;
                font-weight: 600;
            }}
            #addMoreBtn:hover {{
                background-color: #DBEAFE;
            }}
            #fileList {{
                background: transparent;
                outline: none;
            }}
            #fileList::item {{
                background: transparent;
                border: none;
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
            QScrollBar::handle:vertical:hover {{
                background: #94A3B8;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                background: transparent;
                height: 0px;
            }}
            #statusBanner {{
                border-radius: 12px;
            }}
            #statusBanner[kind="success"] {{
                background-color: #ECFDF5;
                border: 1px solid #A7F3D0;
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
            #fuseProgress {{
                background-color: #E2E8F0;
                border: none;
                border-radius: 2px;
            }}
            #fuseProgress::chunk {{
                background-color: #2563EB;
                border-radius: 2px;
            }}
            #outputBar {{
                background-color: #F8FAFC;
                border: 1.5px solid #DCE4EE;
                border-radius: 12px;
            }}
            #outputBar[focused="true"] {{
                background-color: #FFFFFF;
                border: 1.5px solid #2563EB;
            }}
            #outputBrowseBtn {{
                background-color: transparent;
                border: none;
                border-right: 1px solid #DCE4EE;
                border-top-left-radius: 11px;
                border-bottom-left-radius: 11px;
            }}
            #outputBrowseBtn:hover {{
                background-color: #EFF6FF;
            }}
            #outputEdit {{
                background-color: transparent;
                border: none;
                padding: 0 12px;
                font-size: 13px;
                color: #0F172A;
            }}
            #clearBtn {{
                background-color: #FFFFFF;
                border: 1.5px solid #DCE4EE;
                border-radius: 16px;
                font-size: 12px;
                font-weight: 700;
                letter-spacing: 0.5px;
                color: #334155;
            }}
            #clearBtn:hover {{
                background-color: #FEF2F2;
                border-color: #FCA5A5;
                color: #DC2626;
            }}
            #clearBtn:pressed {{
                background-color: #FEE2E2;
            }}
            #clearBtn:disabled {{
                background-color: #F8FAFC;
                border-color: #E2E8F0;
                color: #94A3B8;
            }}
            #fuseBtn {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3B82F6, stop:1 #2563EB);
                border: none;
                border-radius: 16px;
                font-size: 13px;
                font-weight: 700;
                letter-spacing: 0.7px;
                color: #FFFFFF;
            }}
            #fuseBtn:hover {{
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2563EB, stop:1 #1D4ED8);
            }}
            #fuseBtn:pressed {{
                background: #1E40AF;
            }}
            #fuseBtn:disabled {{
                background: #E2E8F0;
                color: #94A3B8;
            }}
            QSizeGrip {{
                background: transparent;
            }}
            """
        )

    def _update_output_hint(self, text: str) -> None:
        cleaned = text.strip().strip('"')
        if cleaned.lower().endswith(".pdf"):
            self.out_hint.setText("Saves to custom filename")
        else:
            self.out_hint.setText("Auto-names as fused_YYYYMMDD_HHMMSS.pdf")

    def _refresh_controls(self) -> None:
        count, total_pages, has_unknown = self.drop_zone.file_list.summary()
        self.title_bar.set_summary(count, total_pages, has_unknown)
        busy = self._worker is not None
        self.clear_btn.setEnabled(count > 0 and not busy)
        self.fuse_btn.setEnabled(count > 0 and not busy)
        if not busy:
            self.fuse_btn.setText(f"  FUSE ({count})" if count >= 2 else "  FUSE")

    def _select_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select PDF files in order",
            str(default_downloads_dir()),
            "PDF Files (*.pdf)",
        )
        if files:
            self._on_files_added([Path(f) for f in files])

    def _on_files_added(self, raw_paths: list[Path]) -> None:
        pdfs = [p for p in raw_paths if p.is_file() and p.suffix.lower() == ".pdf"]
        if not pdfs:
            self.banner.show_error("Only .pdf files can be added.")
            return
        self.banner.setVisible(False)
        self.drop_zone.file_list.add_files(pdfs)

    def _clear_all(self) -> None:
        self.banner.setVisible(False)
        self.drop_zone.file_list.clear_all()

    def _browse_output_folder(self) -> None:
        raw = self.output_edit.text().strip().strip('"')
        current = Path(raw).expanduser() if raw else default_downloads_dir()
        start_dir = current.parent if current.suffix.lower() == ".pdf" and current.parent.exists() else current
        if not start_dir.is_dir():
            start_dir = default_downloads_dir()

        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder", str(start_dir))
        if folder:
            self.output_edit.setText(folder)

    def _set_busy(self, busy: bool) -> None:
        self.browse_btn.setEnabled(not busy)
        self.output_edit.setEnabled(not busy)
        self.drop_zone.setEnabled(not busy)
        self.progress_bar.setVisible(busy)
        if busy:
            self.clear_btn.setEnabled(False)
            self.fuse_btn.setEnabled(False)
            self.progress_bar.setRange(0, max(1, self.drop_zone.file_list.count()))
            self.progress_bar.setValue(0)
            self.fuse_btn.setText("  FUSING...")
        else:
            self._refresh_controls()

    def _fuse_pdfs(self) -> None:
        input_paths = self.drop_zone.file_list.get_paths()
        if not input_paths:
            self.banner.show_error("Add at least one PDF file first.")
            return

        try:
            output_path = build_output_path(self.output_edit.text(), input_paths)
        except Exception as exc:
            self.banner.show_error(str(exc))
            return

        self.banner.setVisible(False)
        self._worker = FuseWorker(input_paths, output_path)
        self._worker.progress.connect(self._on_fuse_progress)
        self._worker.finished_ok.connect(self._on_fuse_success)
        self._worker.failed.connect(self._on_fuse_error)
        self._worker.finished.connect(self._on_worker_done)
        self._set_busy(True)
        self._worker.start()

    def _on_fuse_progress(self, current: int, total: int, _name: str) -> None:
        self.progress_bar.setValue(current)
        self.fuse_btn.setText(f"  FUSING {current}/{total}...")

    def _on_fuse_success(self, output_path: str, file_count: int, total_pages: int) -> None:
        self.banner.show_success(output_path, file_count, total_pages)

    def _on_fuse_error(self, message: str) -> None:
        self.banner.show_error(message)

    def _on_worker_done(self) -> None:
        self._worker = None
        self._set_busy(False)


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    font = QFont()
    font.setFamilies(["Inter", "Segoe UI", "Ubuntu", "Noto Sans", "Helvetica Neue", "Sans Serif"])
    font.setPixelSize(13)
    app.setFont(font)

    window = PdfFuserWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
