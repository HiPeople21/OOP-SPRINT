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

class MainView(QWidget):
    def __init__(self):
        super().__init__()
        self.create_account_ui()

    def create_account_ui(self):
        # Return user inputs to Controller
        def get_inputs(self):
            return {
                "name": self.name_input.text(),
                "password": self.password_input.text(),
                "confirm": self.confirm_input.text(),
                "key": self.key_input.text()
            }
    
        # Display error message requested by Controller
        def show_error(self, message):
            QMessageBox.warning(self, "Error", message)
    
        # Display success message requested by Controller
        def show_success(self, message):
            QMessageBox.information(self, "Success", message)
    
        # Change password visibility
        def toggle_password_visibility(self, checked):
            mode = (
                QLineEdit.EchoMode.Normal if checked
                else QLineEdit.EchoMode.Password
            )
            self.password_input.setEchoMode(mode)
            self.confirm_input.setEchoMode(mode)
    
        # Clear displayed input fields
        def clear_inputs(self):
            self.name_input.clear()
            self.password_input.clear()
            self.confirm_input.clear()
            self.key_input.clear()
        # Window configuration
        self.setWindowTitle("Create Account")
        self.setFixedSize(450, 300)

        main_layout = QVBoxLayout()
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Title
        title_label = QLabel("Create a New Account")
        title_label.setStyleSheet(
            "font-size: 18px; font-weight: bold; margin-bottom: 10px;"
        )
        main_layout.addWidget(title_label)

        # Name Field
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Full Name")
        main_layout.addWidget(self.name_input)

        # Password Horizontal Layout
        password_layout = QHBoxLayout()

        # Password Field
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        password_layout.addWidget(self.password_input)

        # Show Passwords Checkbox
        self.show_password_check = QCheckBox("Show Passwords")
        self.show_password_check.toggled.connect(
            toggle_password_visibility()
        )
        password_layout.addWidget(self.show_password_check)

        # Add horizontal layout to main vertical layout
        main_layout.addLayout(password_layout)

        # Confirm Password Field
        self.confirm_input = QLineEdit()
        self.confirm_input.setPlaceholderText("Confirm Password")
        self.confirm_input.setEchoMode(QLineEdit.EchoMode.Password)
        main_layout.addWidget(self.confirm_input)

        # Key Field
        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("Key if applicable")
        self.key_input.setEchoMode(QLineEdit.EchoMode.Password)
        main_layout.addWidget(self.key_input)

        # Register Button
        self.submit_btn = QPushButton("Register")

        # PLACEHOLDER: Controller registration method
        # self.submit_btn.clicked.connect(controller.handle_register)

        main_layout.addWidget(self.submit_btn)

        # Switch to Login Page
        self.login_btn = QPushButton("Already have an account? Log in")
        self.login_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                color: #3498db;
                font-size: 12px;
            }
            QPushButton:hover {
                text-decoration: underline;
            }
        """)

        # PLACEHOLDER: Controller navigation method
        # self.login_btn.clicked.connect(controller.show_login_page)

        main_layout.addWidget(self.login_btn)

        self.setLayout(main_layout)

    def login_screen(self):

        def toggle_password_visibility(self):
            if self.password_visibile:
                self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
                self.password_visible_button.setText("view password")
                self.password_visibile = False
            else:
                self.password_input.setEchoMode(QLineEdit.EchoMode.Normal)
                self.password_visible_button.setText("hide password")
                self.password_visibile = True

        def enter_button_clicked(self):
            name = self.name_input.text()
            password = self.password_input.text()

            if name and password:
                self.entered = True
                print(f"Name: {name}, Password: {password}")
            else:
                print("Please enter both name and password.")

            self.setWindowTitle("Log-in or Sign-up")

        

        self.name_input = QLineEdit()

        self.password_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter your full name:  ")
        
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("Enter your password:  ")

        self.password_visible_button = QPushButton("view password")
        self.password_visible_button.clicked.connect(toggle_password_visibility)

        self.enter_button = QPushButton("Enter")
        self.enter_button.clicked.connect(enter_button_clicked)

        self.status_input = QCheckBox("Active users only")

        self.filter_button = QPushButton("Filter")

        self.table = QTableWidget()

        self.label = QLabel("")

        # Create layout
        layout = QVBoxLayout()

        layout.addWidget(QLabel("Full Name"))
        layout.addWidget(self.name_input)

        password_layout = QHBoxLayout()

        # Password Horizontal Layout
        password_layout = QHBoxLayout()

        # Password Field
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        password_layout.addWidget(self.password_input)

        # Show Passwords Checkbox
        self.show_password_check = QCheckBox("Show Passwords")
        self.show_password_check.toggled.connect(toggle_password_visibility)
        password_layout.addWidget(self.show_password_check)

        
        layout.addLayout(password_layout)
        layout.addWidget(self.enter_button)

        self.setLayout(layout)


# Standalone UI testing only
if __name__ == "__main__":
    app = QApplication(sys.argv)
    main_view = MainView()
    main_view.show()
    sys.exit(app.exec())
