"""Qt compatibility layer supporting both PyQt6 and PyQt5, plus shared animation widgets.

Existing views in this repository use PyQt6, and the local runtime provides PyQt6;
this module prefers PyQt6 and falls back to PyQt5 seamlessly if PyQt5 is installed.
"""

from __future__ import annotations

try:
    from PyQt6 import QtCore, QtGui, QtWidgets
    from PyQt6.QtCore import (
        QEasingCurve,
        QPoint,
        QPointF,
        QPropertyAnimation,
        QRect,
        QRectF,
        QSize,
        Qt,
        QTimer,
        pyqtSignal,
    )
    from PyQt6.QtGui import (
        QBrush,
        QColor,
        QConicalGradient,
        QCursor,
        QFont,
        QLinearGradient,
        QPainter,
        QPainterPath,
        QPen,
        QRadialGradient,
    )
    from PyQt6.QtWidgets import (
        QAbstractItemView,
        QApplication,
        QButtonGroup,
        QCheckBox,
        QComboBox,
        QDoubleSpinBox,
        QFrame,
        QGraphicsDropShadowEffect,
        QGraphicsOpacityEffect,
        QGridLayout,
        QHBoxLayout,
        QHeaderView,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QSpacerItem,
        QSpinBox,
        QStackedWidget,
        QTableWidget,
        QTableWidgetItem,
        QVBoxLayout,
        QWidget,
    )

    QT_BINDING = "PyQt6"
    ALIGN_CENTER = Qt.AlignmentFlag.AlignCenter
    ALIGN_LEFT = Qt.AlignmentFlag.AlignLeft
    ALIGN_RIGHT = Qt.AlignmentFlag.AlignRight
    ALIGN_VCENTER = Qt.AlignmentFlag.AlignVCenter
    ALIGN_TOP = Qt.AlignmentFlag.AlignTop
    ECHO_PASSWORD = QLineEdit.EchoMode.Password
    ECHO_NORMAL = QLineEdit.EchoMode.Normal
    CURSOR_HAND = Qt.CursorShape.PointingHandCursor
    FRAME_NO_FRAME = QFrame.Shape.NoFrame
    ANTIALIASING = QPainter.RenderHint.Antialiasing
    TEXT_ANTIALIASING = QPainter.RenderHint.TextAntialiasing
    NO_PEN = Qt.PenStyle.NoPen
    SOLID_LINE = Qt.PenStyle.SolidLine
    EASE_OUT_CUBIC = QEasingCurve.Type.OutCubic
    EASE_IN_OUT_QUAD = QEasingCurve.Type.InOutQuad
    EDIT_NONE = QAbstractItemView.EditTrigger.NoEditTriggers
    SELECT_ROWS = QAbstractItemView.SelectionBehavior.SelectRows
    HEADER_STRETCH = QHeaderView.ResizeMode.Stretch
    HEADER_RESIZE_CONTENTS = QHeaderView.ResizeMode.ResizeToContents
    POLICY_EXPANDING = QSizePolicy.Policy.Expanding
    POLICY_PREFERRED = QSizePolicy.Policy.Preferred
    POLICY_FIXED = QSizePolicy.Policy.Fixed
    SCROLL_AS_NEEDED = Qt.ScrollBarPolicy.ScrollBarAsNeeded
    SCROLL_OFF = Qt.ScrollBarPolicy.ScrollBarAlwaysOff

    def exec_app(app: QApplication) -> int:
        return app.exec()

except ImportError:
    from PyQt5 import QtCore, QtGui, QtWidgets
    from PyQt5.QtCore import (
        QEasingCurve,
        QPoint,
        QPointF,
        QPropertyAnimation,
        QRect,
        QRectF,
        QSize,
        Qt,
        QTimer,
        pyqtSignal,
    )
    from PyQt5.QtGui import (
        QBrush,
        QColor,
        QConicalGradient,
        QCursor,
        QFont,
        QLinearGradient,
        QPainter,
        QPainterPath,
        QPen,
        QRadialGradient,
    )
    from PyQt5.QtWidgets import (
        QAbstractItemView,
        QApplication,
        QButtonGroup,
        QCheckBox,
        QComboBox,
        QDoubleSpinBox,
        QFrame,
        QGraphicsDropShadowEffect,
        QGraphicsOpacityEffect,
        QGridLayout,
        QHBoxLayout,
        QHeaderView,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QSpacerItem,
        QSpinBox,
        QStackedWidget,
        QTableWidget,
        QTableWidgetItem,
        QVBoxLayout,
        QWidget,
    )

    QT_BINDING = "PyQt5"
    ALIGN_CENTER = Qt.AlignCenter
    ALIGN_LEFT = Qt.AlignLeft
    ALIGN_RIGHT = Qt.AlignRight
    ALIGN_VCENTER = Qt.AlignVCenter
    ALIGN_TOP = Qt.AlignTop
    ECHO_PASSWORD = QLineEdit.Password
    ECHO_NORMAL = QLineEdit.Normal
    CURSOR_HAND = Qt.PointingHandCursor
    FRAME_NO_FRAME = QFrame.NoFrame
    ANTIALIASING = QPainter.Antialiasing
    TEXT_ANTIALIASING = QPainter.TextAntialiasing
    NO_PEN = Qt.NoPen
    SOLID_LINE = Qt.SolidLine
    EASE_OUT_CUBIC = QEasingCurve.OutCubic
    EASE_IN_OUT_QUAD = QEasingCurve.InOutQuad
    EDIT_NONE = QAbstractItemView.NoEditTriggers
    SELECT_ROWS = QAbstractItemView.SelectRows
    HEADER_STRETCH = QHeaderView.Stretch
    HEADER_RESIZE_CONTENTS = QHeaderView.ResizeToContents
    POLICY_EXPANDING = QSizePolicy.Expanding
    POLICY_PREFERRED = QSizePolicy.Preferred
    POLICY_FIXED = QSizePolicy.Fixed
    SCROLL_AS_NEEDED = Qt.ScrollBarAsNeeded
    SCROLL_OFF = Qt.ScrollBarAlwaysOff

    def exec_app(app: QApplication) -> int:
        return app.exec_()


class FadeStackedWidget(QStackedWidget):
    """QStackedWidget with smooth opacity fade-in transitions between screens."""

    def __init__(self, parent: QWidget | None = None, duration_ms: int = 240) -> None:
        super().__init__(parent)
        self._duration_ms = duration_ms
        self._anim: QPropertyAnimation | None = None

    def setCurrentWidgetAnimated(self, widget: QWidget) -> None:
        idx = self.indexOf(widget)
        if idx >= 0:
            self.setCurrentIndexAnimated(idx)

    def setCurrentIndexAnimated(self, index: int) -> None:
        if index < 0 or index >= self.count():
            return
        if index == self.currentIndex():
            return
        super().setCurrentIndex(index)
        target = self.widget(index)
        if target is None:
            return

        effect = QGraphicsOpacityEffect(target)
        effect.setOpacity(0.0)
        target.setGraphicsEffect(effect)

        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(self._duration_ms)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(EASE_OUT_CUBIC)

        def _cleanup() -> None:
            # Clear effect once visible so child widgets render crisply without offscreen caching
            if target.graphicsEffect() is effect:
                target.setGraphicsEffect(None)

        anim.finished.connect(_cleanup)
        self._anim = anim
        anim.start()


class AnimatedBalanceLabel(QLabel):
    """Currency label that smoothly counts up/down and flashes emerald/crimson on changes."""

    def __init__(
        self,
        initial_value: float = 0.0,
        base_color: str = "#F5D061",
        win_color: str = "#34D399",
        loss_color: str = "#F87171",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._current_value = float(initial_value)
        self._start_value = float(initial_value)
        self._target_value = float(initial_value)
        self._step = 0
        self._total_steps = 16
        self._base_color = base_color
        self._win_color = win_color
        self._loss_color = loss_color

        self._timer = QTimer(self)
        self._timer.setInterval(22)
        self._timer.timeout.connect(self._tick)

        self._reset_timer = QTimer(self)
        self._reset_timer.setSingleShot(True)
        self._reset_timer.setInterval(650)
        self._reset_timer.timeout.connect(lambda: self._apply_color(self._base_color))

        self._apply_color(self._base_color)
        self.setText(f"${self._current_value:,.2f}")

    def _apply_color(self, hex_color: str) -> None:
        self.setStyleSheet(
            f"color: {hex_color}; font-size: 20px; font-weight: 800; "
            f"font-family: 'Segoe UI', 'Consolas', sans-serif; background: transparent;"
        )

    def set_balance(self, value: float, animate: bool = True) -> None:
        target = round(float(value), 2)
        if not animate or abs(target - self._current_value) < 0.005:
            self._timer.stop()
            self._current_value = target
            self._target_value = target
            self.setText(f"${self._current_value:,.2f}")
            self._apply_color(self._base_color)
            return

        delta = target - self._current_value
        self._start_value = self._current_value
        self._target_value = target
        self._step = 0
        self._apply_color(self._win_color if delta > 0 else self._loss_color)
        self._timer.start()

    def _tick(self) -> None:
        self._step += 1
        t = min(1.0, self._step / self._total_steps)
        eased = 1.0 - (1.0 - t) ** 3
        self._current_value = self._start_value + (self._target_value - self._start_value) * eased
        self.setText(f"${self._current_value:,.2f}")
        if self._step >= self._total_steps:
            self._timer.stop()
            self._current_value = self._target_value
            self.setText(f"${self._current_value:,.2f}")
            self._reset_timer.start()
