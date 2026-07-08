import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import Qt, QDate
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
)

from storage.todo_storage import TodoStorage

class ReminderPanel(QWidget):
    """DeskCat Reminder Window."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.storage = TodoStorage()

        self.setWindowTitle("DeskCat Tasks")
        self.setWindowFlags(Qt.Widget)

        # self.setAttribute(Qt.WA_TranslucentBackground)

        self.setFixedSize(420, 520)

        self.setStyleSheet("""
            QWidget{
                background:#2d2218;
                color:white;
                font-size:13px;
            }

            QLabel{
                color:#f6e7c8;
                font-size:18px;
                font-weight:bold;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("DeskCat Tasks")
        title.setAlignment(Qt.AlignCenter)

        layout.addWidget(title)

        layout.addSpacing(15)

        task_label = QLabel("Task")
        task_label.setStyleSheet("font-size:13px;font-weight:normal;")

        layout.addWidget(task_label)

        self.task_input = QLineEdit()
        self.task_input.setPlaceholderText("Example : Meeting with Team")

        layout.addWidget(self.task_input)

        date_label = QLabel("Date")
        date_label.setStyleSheet("font-size:13px;font-weight:normal;")

        layout.addWidget(date_label)

        self.date_edit = QDateEdit()

        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())

        layout.addWidget(self.date_edit)

        shortcut_layout = QHBoxLayout()

        self.today_btn = QPushButton("Today")
        shortcut_layout.addWidget(self.today_btn)

        self.tomorrow_btn = QPushButton("Tomorrow")
        shortcut_layout.addWidget(self.tomorrow_btn)

        self.week_btn = QPushButton("Wednesday")

        shortcut_layout.addWidget(self.week_btn)

        layout.addLayout(shortcut_layout)

        self.add_btn = QPushButton("➕ Add Task")
        layout.addWidget(self.add_btn)

        upcoming = QLabel("Upcoming Tasks")
        upcoming.setStyleSheet("font-size:15px;")
        layout.addWidget(upcoming)

        self.task_list = QListWidget()
        layout.addWidget(self.task_list)

        print("ReminderPanel created")
        print(self.parent())
        print(self.geometry())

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