import sys
from PyQt6.QtCore import Qt, QSize, QRect, QPoint, QMargins, QTimer, QEvent 
from PyQt6.QtGui import QFont, QIcon, QPixmap, QPalette, QColor
from PyQt6.QtWidgets import (QApplication,              
    QWidget,
    QLabel,
    QLineEdit,
    QComboBox,
    QCheckBox,
    QPushButton,
    QVBoxLayout,
    QTableWidget,
    QTableWidgetItem)

roles = ["Admin", "City Director", "Manager", "Customer"]

class AdminView(QWidget):

    def __init__(self):
        super().__init__()

        self.resize(500, 400)
        self.password_visibile = False

        self.login_screen()

    def toggle_password_visibility(self):
        if self.password_visibile:
            self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.password_visible_button.setText("view password")
            self.password_visibile = False
        else:
            self.password_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.password_visible_button.setText("hide password")
            self.password_visibile = True

    def login_screen(self):

        self.setWindowTitle("Log-in or Sign-up")

        self.name_input = QLineEdit()

        self.password_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter your full name:  ")
        
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("Enter your password:  ")

        self.password_visible_button = QPushButton("view password")
        self.password_visible_button.clicked.connect(self.toggle_password_visibility)

        self.status_input = QCheckBox(
            "Active users only"
        )

        self.filter_button = QPushButton("Filter")

        self.table = QTableWidget()

        self.label = QLabel("")

        # Create layout
        layout = QVBoxLayout()

        layout.addWidget(QLabel("Full Name"))
        layout.addWidget(self.name_input)

        layout.addWidget(QLabel("Password"))
        layout.addWidget(self.password_input)
        self.password_input.setFixedWidth(360)

        layout.addWidget(self.password_visible_button)
        self.password_visible_button.setFixedWidth(110)
        layout.setAlignment(self.password_visible_button, Qt.AlignmentFlag.AlignRight)



        self.setLayout(layout)

    def display_data(self, df):
        pass  # Placeholder for method to display data in the table


if __name__ == "__main__":
    app = QApplication(sys.argv)
    admin_view = AdminView()
    admin_view.show()
    sys.exit(app.exec())
