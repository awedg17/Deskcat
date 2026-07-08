import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import Qt, QDate, QRect, QRectF, Signal, QPropertyAnimation, QParallelAnimationGroup, QEasingCurve, Property
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QBrush
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QDateEdit,
    QStackedWidget,
)

from storage.todo_storage import TodoStorage


class _ReminderCard(QWidget):
    """Rounded card with shadow, painted directly (no graphics effects)."""

    BACKGROUND_COLOR = QColor("#3a2c1f")
    BORDER_COLOR = QColor("#5c4830")
    CORNER_RADIUS = 12
    SHADOW_BLUR = 14
    SHADOW_OFFSET = 4

    def __init__(self, parent=None):
        super().__init__(parent)
        self._opacity = 1.0

    def set_opacity(self, value: float):
        self._opacity = max(0.0, min(1.0, value))
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        # Clear first.
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(), Qt.transparent)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

        painter.setOpacity(self._opacity)

        # Draw soft shadow manually.
        shadow_color = QColor(0, 0, 0, int(51 * self._opacity))
        for i in range(self.SHADOW_BLUR, 0, -2):
            alpha = int((51 / self.SHADOW_BLUR) * (self.SHADOW_BLUR - i))
            shadow_color.setAlpha(alpha)
            painter.setBrush(shadow_color)
            painter.setPen(Qt.NoPen)
            path = QPainterPath()
            path.addRoundedRect(
                QRectF(self.rect()).adjusted(
                    0.5 + i / 2,
                    0.5 + i / 2 + self.SHADOW_OFFSET,
                    -0.5 - i / 2,
                    -0.5 - i / 2 + self.SHADOW_OFFSET,
                ),
                self.CORNER_RADIUS,
                self.CORNER_RADIUS,
            )
            painter.drawPath(path)

        # Draw card body.
        path = QPainterPath()
        path.addRoundedRect(
            QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
            self.CORNER_RADIUS,
            self.CORNER_RADIUS,
        )

        painter.setPen(QPen(self.BORDER_COLOR, 1))
        painter.setBrush(self.BACKGROUND_COLOR)
        painter.drawPath(path)
        painter.end()


class ReminderPanel(QWidget):
    """DeskCat Reminder panel: compact card with fade+scale animation,
    no graphics effects (they conflict with 30fps canvas repaints)."""

    WIDTH = 280

    OPEN_MS = 165
    CLOSE_MS = 120
    SCALE_FROM = 0.96

    close_requested = Signal()
    task_added = Signal(str, str)  # title, date

    def __init__(self, parent=None):
        super().__init__(parent)
        self.storage = TodoStorage()
        self._editing_index = None
        self._anim_group = None
        self._opacity = 1.0

        self.setWindowTitle("DeskCat Tasks")
        self.setWindowFlags(Qt.Widget)
        self.setFixedWidth(self.WIDTH)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.card = _ReminderCard(self)
        outer.addWidget(self.card)

        self.setStyleSheet("""
            QWidget {
                color:#f6e7c8;
                font-size:13px;
            }
            QLabel#title {
                font-size:16px;
                font-weight:bold;
            }
            QLabel#fieldLabel {
                font-size:12px;
                color:#c9b590;
            }
            QPushButton {
                background:#4a3a26;
                color:#f6e7c8;
                border:none;
                border-radius:6px;
                padding:5px 10px;
            }
            QPushButton:hover {
                background:#5c4830;
            }
            QLineEdit, QDateEdit {
                background:#2d2218;
                border:1px solid #4a3a26;
                border-radius:6px;
                padding:5px;
            }
            QListWidget {
                background:transparent;
                border:none;
            }
        """)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Reminder")
        title.setObjectName("title")
        header.addWidget(title)
        header.addStretch()

        self.primary_btn = QPushButton("Add")
        self.primary_btn.clicked.connect(self._on_primary_clicked)
        header.addWidget(self.primary_btn)

        self.close_btn = QPushButton("Close")
        self.close_btn.clicked.connect(self._on_close_clicked)
        header.addWidget(self.close_btn)

        card_layout.addLayout(header)

        self.stack = QStackedWidget()
        card_layout.addWidget(self.stack)

        self.list_page = self._build_list_page()
        self.form_page = self._build_form_page()
        self.stack.addWidget(self.list_page)
        self.stack.addWidget(self.form_page)

        self._refresh_list()

        self.setFocusPolicy(Qt.StrongFocus)
        self.adjustSize()

    # ===== OPACITY PROPERTY =====

    def _get_opacity(self) -> float:
        return self._opacity

    def _set_opacity(self, value: float):
        self._opacity = max(0.0, min(1.0, value))
        self.card.set_opacity(self._opacity)
        self.update()

    opacity = Property(float, _get_opacity, _set_opacity)

    # ===== PAGES =====

    def _build_list_page(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)

        self.task_list = QListWidget()
        self.task_list.setSpacing(6)
        self.task_list.setMaximumHeight(260)
        v.addWidget(self.task_list)

        return page

    def _build_form_page(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        task_label = QLabel("Task")
        task_label.setObjectName("fieldLabel")
        v.addWidget(task_label)

        self.task_input = QLineEdit()
        self.task_input.setPlaceholderText("Example : Meeting with Team")
        v.addWidget(self.task_input)

        date_label = QLabel("Date")
        date_label.setObjectName("fieldLabel")
        v.addWidget(date_label)

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        v.addWidget(self.date_edit)

        shortcut_layout = QHBoxLayout()

        today_btn = QPushButton("Today")
        today_btn.clicked.connect(lambda: self.date_edit.setDate(QDate.currentDate()))
        shortcut_layout.addWidget(today_btn)

        tomorrow_btn = QPushButton("Tomorrow")
        tomorrow_btn.clicked.connect(lambda: self.date_edit.setDate(QDate.currentDate().addDays(1)))
        shortcut_layout.addWidget(tomorrow_btn)

        v.addLayout(shortcut_layout)
        v.addStretch()

        return page

    # ===== VIEW SWITCHING =====

    def _on_primary_clicked(self):
        if self.stack.currentWidget() is self.list_page:
            self._open_form(editing_index=None)
        else:
            self._save_task()

    def _on_close_clicked(self):
        if self.stack.currentWidget() is self.form_page:
            self._back_to_list()
        else:
            self.close_requested.emit()

    def _open_form(self, editing_index):
        self._editing_index = editing_index

        if editing_index is None:
            self.task_input.clear()
            self.date_edit.setDate(QDate.currentDate())
        else:
            task = self.storage.load()[editing_index]
            self.task_input.setText(task["title"])
            date = QDate.fromString(task["date"], "yyyy-MM-dd")
            self.date_edit.setDate(date if date.isValid() else QDate.currentDate())

        self.primary_btn.setText("Save")
        self.close_btn.setText("Cancel")
        self.stack.setCurrentWidget(self.form_page)
        self.adjustSize()

    def _back_to_list(self):
        self._editing_index = None
        self.primary_btn.setText("Add")
        self.close_btn.setText("Close")
        self.stack.setCurrentWidget(self.list_page)
        self._refresh_list()
        self.adjustSize()

    # ===== TASK ACTIONS =====

    def _save_task(self):
        title = self.task_input.text().strip()
        if not title:
            return

        date_str = self.date_edit.date().toString("yyyy-MM-dd")
        is_new = self._editing_index is None

        if is_new:
            self.storage.add(title, date_str)
        else:
            self.storage.update(self._editing_index, {
                "title": title,
                "date": date_str,
                "done": False,
            })

        self._back_to_list()

        if is_new:
            self.task_added.emit(title, date_str)

    def _delete_task(self, index: int):
        self.storage.delete(index)
        self._refresh_list()

    def _refresh_list(self):
        self.task_list.clear()

        for index, task in enumerate(self.storage.load()):
            item = QListWidgetItem(self.task_list)
            row = self._build_row(index, task)
            item.setSizeHint(row.sizeHint())
            self.task_list.addItem(item)
            self.task_list.setItemWidget(item, row)

    def _build_row(self, index: int, task: dict) -> QWidget:
        row = QWidget()
        row.setStyleSheet("background:#2d2218; border-radius:6px;")
        h = QHBoxLayout(row)
        h.setContentsMargins(10, 6, 10, 6)

        label = QLabel(f"{task.get('date', '')}  {task.get('title', '')}")
        label.setWordWrap(True)
        h.addWidget(label)
        h.addStretch()

        edit_btn = QPushButton("Edit")
        edit_btn.clicked.connect(lambda _checked, i=index: self._open_form(editing_index=i))
        h.addWidget(edit_btn)

        delete_btn = QPushButton("Del")
        delete_btn.clicked.connect(lambda _checked, i=index: self._delete_task(i))
        h.addWidget(delete_btn)

        return row

    # ===== OPEN/CLOSE ANIMATION =====

    def show_animated(self):
        """Fade + scale in, in place."""
        self.adjustSize()

        final_rect = QRect(self.pos(), self.size())
        start_rect = self._scaled_rect(final_rect, self.SCALE_FROM)

        self._opacity = 0.0
        self.card.set_opacity(0.0)
        self.setGeometry(start_rect)
        self.show()
        self.raise_()
        self.setFocus()

        self._run_animation(start_rect, final_rect, 0.0, 1.0, self.OPEN_MS, on_finished=None)

    def hide_animated(self):
        """Fade + scale out in place, then actually hide."""
        if not self.isVisible():
            return

        final_rect = QRect(self.pos(), self.size())
        end_rect = self._scaled_rect(final_rect, self.SCALE_FROM)

        self._run_animation(final_rect, end_rect, 1.0, 0.0, self.CLOSE_MS, on_finished=self.hide)

    def _run_animation(self, start_rect, end_rect, start_opacity, end_opacity, duration_ms, on_finished):
        self._anim_group = QParallelAnimationGroup(self)

        fade = QPropertyAnimation(self, b"opacity", self)
        fade.setDuration(duration_ms)
        fade.setStartValue(start_opacity)
        fade.setEndValue(end_opacity)
        fade.setEasingCurve(QEasingCurve.OutCubic if end_opacity > start_opacity else QEasingCurve.InCubic)

        scale = QPropertyAnimation(self, b"geometry", self)
        scale.setDuration(duration_ms)
        scale.setStartValue(start_rect)
        scale.setEndValue(end_rect)
        scale.setEasingCurve(fade.easingCurve())

        self._anim_group.addAnimation(fade)
        self._anim_group.addAnimation(scale)
        if on_finished is not None:
            self._anim_group.finished.connect(on_finished)
        self._anim_group.start()

    @staticmethod
    def _scaled_rect(rect: QRect, factor: float) -> QRect:
        w = int(rect.width() * factor)
        h = int(rect.height() * factor)
        center = rect.center()
        return QRect(center.x() - w // 2, center.y() - h // 2, w, h)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self.close_requested.emit()
        else:
            super().keyPressEvent(event)

# ===================================================
# TEST ONLY
# ===================================================

if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)

    w = ReminderPanel()
    w.show()

    sys.exit(app.exec())
