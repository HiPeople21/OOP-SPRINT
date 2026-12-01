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

class AdminView(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Admin Management")
        self.resize(500, 400)

        # Create widgets
        self.role_input = QComboBox()
        self.role_input.addItems([
            "All", "Admin", "User", "Guest"
        ])

        self.status_input = QCheckBox(
            "Active users only"
        )

        self.filter_button = QPushButton("Filter")

        self.table = QTableWidget()

        self.label = QLabel("")

        # Create layout
        layout = QVBoxLayout()

        layout.addWidget(QLabel("Role"))
        layout.addWidget(self.role_input)

        layout.addWidget(self.status_input)
        layout.addWidget(self.filter_button)
        layout.addWidget(self.table)
        layout.addWidget(self.label)

        self.setLayout(layout)

    def display_data(self, df):


