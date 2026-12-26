# PySide6 arayüz animasyon yardımcıları ve akıcı mouse-hover yan menü bileşeni

from typing import Callable

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QPoint,
    QPropertyAnimation,
    QRect,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import QColor, QEnterEvent, QShowEvent
from PySide6.QtWidgets import QDialog, QFrame, QGraphicsDropShadowEffect, QWidget


def fade_in_widget(widget: QWidget, duration_ms: int = 210) -> None:
    # Sekme değişiminde yumuşak kayma geçişi uygula
    target_pos = QPoint(0, 0)
    start_pos = QPoint(0, 8)
    anim = QPropertyAnimation(widget, b"pos", widget)
    anim.setDuration(duration_ms)
    anim.setStartValue(start_pos)
    anim.setEndValue(target_pos)
    anim.setEasingCurve(QEasingCurve.Type.OutQuart)
    widget.setProperty("_active_slide_anim", anim)
    anim.start()


def animate_number(
    parent: QObject,
    end_value: float,
    formatter: Callable[[float], None],
    duration_ms: int = 420,
) -> QVariantAnimation:
    # KPI kartlarındaki sayısal değerleri yumuşak geçişle saydır
    anim = QVariantAnimation(parent)
    anim.setDuration(duration_ms)
    anim.setStartValue(0.0)
    anim.setEndValue(float(end_value))
    anim.setEasingCurve(QEasingCurve.Type.OutQuart)
    anim.valueChanged.connect(lambda val: formatter(float(val)))
    anim.start()
    return anim


class HoverSidebar(QFrame):
    # Sağ içeriği kaydırmadan overlay olarak 60fps yumuşak açılıp kapanan yan menü

    LABEL_REVEAL_WIDTH = 175

    expansionChanged = Signal(bool)
    labelsVisibleChanged = Signal(bool)

    def __init__(
        self,
        collapsed_width: int = 72,
        expanded_width: int = 244,
        duration_ms: int = 240,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.collapsed_width = collapsed_width
        self.expanded_width = expanded_width
        self.duration_ms = duration_ms
        self._expanded = False
        self._pinned = False
        self._labels_visible = False
        self._hover_ready = False

        self.setFixedWidth(self.collapsed_width)

        # Açıldığında sağ kenarda yumuşak derinlik gölgesi
        self._shadow = QGraphicsDropShadowEffect(self)
        self._shadow.setBlurRadius(24)
        self._shadow.setOffset(4, 0)
        self._shadow.setColor(QColor(46, 37, 30, 28))
        self._shadow.setEnabled(False)
        self.setGraphicsEffect(self._shadow)

        self._leave_timer = QTimer(self)
        self._leave_timer.setSingleShot(True)
        self._leave_timer.setInterval(130)
        self._leave_timer.timeout.connect(self._collapse_if_unpinned)

        self._anim = QVariantAnimation(self)
        self._anim.setDuration(self.duration_ms)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim_step)
        self._anim.finished.connect(self._on_anim_finished)

    @property
    def is_expanded(self) -> bool:
        return self._expanded

    @property
    def is_pinned(self) -> bool:
        return self._pinned

    @property
    def labels_visible(self) -> bool:
        return self._labels_visible

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        QTimer.singleShot(140, self._enable_hover)

    def _enable_hover(self) -> None:
        self._hover_ready = True

    def _sync_label_visibility(self, current_w: int) -> None:
        should_show = current_w >= self.LABEL_REVEAL_WIDTH
        if should_show != self._labels_visible:
            self._labels_visible = should_show
            self.labelsVisibleChanged.emit(should_show)

    def set_pinned(self, pinned: bool, animate: bool = True) -> None:
        self._pinned = pinned
        self._leave_timer.stop()
        self.set_expanded(pinned, animate=animate)

    def set_expanded(self, expanded: bool, animate: bool = True) -> None:
        self._leave_timer.stop()
        target_w = self.expanded_width if expanded else self.collapsed_width
        changed = expanded != self._expanded
        self._expanded = expanded
        self._shadow.setEnabled(expanded)

        self._anim.stop()
        if not animate:
            self.setFixedWidth(target_w)
            self._sync_label_visibility(target_w)
            if changed:
                self.expansionChanged.emit(expanded)
            return

        if changed:
            self.expansionChanged.emit(expanded)

        self._anim.setStartValue(self.width())
        self._anim.setEndValue(target_w)
        self._anim.start()

    def _on_anim_step(self, value: object) -> None:
        w = int(value)
        self.setFixedWidth(w)
        self._sync_label_visibility(w)

    def _on_anim_finished(self) -> None:
        self._shadow.setEnabled(self._expanded)
        self._sync_label_visibility(self.width())

    def _collapse_if_unpinned(self) -> None:
        if not self._pinned and not self.underMouse():
            self.set_expanded(False, animate=True)

    def enterEvent(self, event: QEnterEvent) -> None:
        super().enterEvent(event)
        if not self._hover_ready:
            return
        self._leave_timer.stop()
        if not self._expanded:
            self.set_expanded(True, animate=True)

    def leaveEvent(self, event: QEvent) -> None:
        super().leaveEvent(event)
        if not self._pinned and self._expanded:
            self._leave_timer.start()


class GlidingSidebarBar(QFrame):
    # Sol menüde aktif sekmeyi takip eden sabit hizalı gösterge çubuğu

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setFixedWidth(3)
        self.setStyleSheet("background-color: #9C7244; border-radius: 1.5px;")
        self._anim = QPropertyAnimation(self, b"geometry", self)
        self._anim.setDuration(220)
        self._anim.setEasingCurve(QEasingCurve.Type.OutQuart)
        self.hide()

    def move_to_button(self, target_btn: QWidget) -> None:
        btn_geo = target_btn.geometry()
        if btn_geo.height() <= 0 or btn_geo.height() > 80:
            return
        bar_h = max(18, btn_geo.height() - 14)
        target_rect = QRect(4, btn_geo.y() + (btn_geo.height() - bar_h) // 2, 3, bar_h)
        if not self.isVisible():
            self.setGeometry(target_rect)
            self.show()
            return
        self._anim.stop()
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(target_rect)
        self._anim.start()


class AnimatedDialog(QDialog):
    # Açılışta yumuşak opaklık geçişiyle beliren temel modal diyalog sınıfı

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._fade_anim: QPropertyAnimation | None = None

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.setWindowOpacity(0.0)
        anim = QPropertyAnimation(self, b"windowOpacity", self)
        anim.setDuration(190)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim = anim
        anim.start()
