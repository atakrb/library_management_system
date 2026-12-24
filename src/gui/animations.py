# PySide6 arayüz animasyon yardımcıları

from typing import Callable

from PySide6.QtCore import (
    QEasingCurve,
    QObject,
    QPoint,
    QPropertyAnimation,
    QRect,
    QVariantAnimation,
)
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import QDialog, QFrame, QWidget


def fade_in_widget(widget: QWidget, duration_ms: int = 190) -> None:
    # Sekme değişiminde yumuşak kayma geçişi uygula
    target_pos = QPoint(0, 0)
    start_pos = QPoint(0, 9)
    anim = QPropertyAnimation(widget, b"pos", widget)
    anim.setDuration(duration_ms)
    anim.setStartValue(start_pos)
    anim.setEndValue(target_pos)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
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


class GlidingSidebarBar(QFrame):
    # Sol menüde aktif sekmeyi takip eden gösterge çubuğu

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setFixedWidth(4)
        self.setStyleSheet("background-color: #C89B53; border-radius: 2px;")
        self._anim = QPropertyAnimation(self, b"geometry", self)
        self._anim.setDuration(220)
        self._anim.setEasingCurve(QEasingCurve.Type.OutQuart)
        self.hide()

    def move_to_button(self, target_btn: QWidget) -> None:
        btn_geo = target_btn.geometry()
        if btn_geo.height() <= 0 or btn_geo.height() > 80:
            return
        bar_h = max(20, btn_geo.height() - 12)
        target_rect = QRect(4, btn_geo.y() + (btn_geo.height() - bar_h) // 2, 4, bar_h)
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
        anim.setDuration(170)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim = anim
        anim.start()
