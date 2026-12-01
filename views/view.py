import sys
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout,
    QHBoxLayout, QStackedWidget, QTableWidget, QTableWidgetItem,
    QAbstractItemView, QHeaderView, QLineEdit, QFormLayout,
    QDialog, QDialogButtonBox, QMessageBox, QComboBox, QCheckBox
)

CUSTOMER_COLUMNS = ['Customer ID', 'Name', 'Surname', 'City', 'Email', 'Phone']
TRANSACTION_COLUMNS = ['Card Number', 'Transaction ID', 'Amount',
                       'Amount Paid', 'Transaction Type', 'Fraud Flag']


class MainView(QWidget):
    """Registration and login presentation; no authentication or storage."""
    register_requested = pyqtSignal(dict)
    login_requested = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.setFixedSize(450, 300)
        self.stack = QStackedWidget()
        layout = QVBoxLayout(self)
        layout.addWidget(self.stack)
        self.create_account_ui()
        self.create_login_ui()
        self.show_register_page()

    def create_account_ui(self):
        self.register_page = QWidget()
        main_layout = QVBoxLayout(self.register_page)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(20, 20, 20, 20)
        title_label = QLabel('Create a New Account')
        title_label.setStyleSheet('font-size: 18px; font-weight: bold;')
        main_layout.addWidget(title_label)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText('Full Name')
        main_layout.addWidget(self.name_input)
        password_layout = QHBoxLayout()
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText('Password')
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        password_layout.addWidget(self.password_input)
        self.show_password_check = QCheckBox('Show Passwords')
        self.show_password_check.toggled.connect(self.toggle_password_visibility)
        password_layout.addWidget(self.show_password_check)
        main_layout.addLayout(password_layout)
        self.confirm_input = QLineEdit()
        self.confirm_input.setPlaceholderText('Confirm Password')
        self.confirm_input.setEchoMode(QLineEdit.EchoMode.Password)
        main_layout.addWidget(self.confirm_input)
        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText('Key if applicable')
        self.key_input.setEchoMode(QLineEdit.EchoMode.Password)
        main_layout.addWidget(self.key_input)
        self.submit_btn = QPushButton('Register')
        # PLACEHOLDER: Controller connects to register_requested.
        self.submit_btn.clicked.connect(lambda: self.register_requested.emit(self.get_inputs()))
        main_layout.addWidget(self.submit_btn)
        self.login_btn = QPushButton('Already have an account? Log in')
        self.login_btn.setStyleSheet(self.link_style())
        self.login_btn.clicked.connect(self.show_login_page)
        main_layout.addWidget(self.login_btn)
        self.stack.addWidget(self.register_page)

    def create_login_ui(self):
        self.login_page = QWidget()
        layout = QVBoxLayout(self.login_page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        title = QLabel('Log in to Banking CRM')
        title.setStyleSheet('font-size: 18px; font-weight: bold;')
        layout.addWidget(title)
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText('Username')
        layout.addWidget(self.username_input)
        row = QHBoxLayout()
        self.login_password_input = QLineEdit()
        self.login_password_input.setPlaceholderText('Password')
        self.login_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        row.addWidget(self.login_password_input)
        self.login_show_password = QCheckBox('Show Password')
        self.login_show_password.toggled.connect(lambda checked: self.login_password_input.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password))
        row.addWidget(self.login_show_password)
        layout.addLayout(row)
        self.login_submit_btn = QPushButton('Log in')
        # PLACEHOLDER: Controller connects to login_requested.
        self.login_submit_btn.clicked.connect(lambda: self.login_requested.emit(self.get_login_inputs()))
        self.login_password_input.returnPressed.connect(self.login_submit_btn.click)
        layout.addWidget(self.login_submit_btn)
        self.register_btn = QPushButton('Need an account? Register')
        self.register_btn.setStyleSheet(self.link_style())
        self.register_btn.clicked.connect(self.show_register_page)
        layout.addWidget(self.register_btn)
        self.stack.addWidget(self.login_page)

    @staticmethod
    def link_style():
        return 'QPushButton { background: transparent; border: none; color: #3498db; font-size: 12px; } QPushButton:hover { text-decoration: underline; }'

    def show_register_page(self):
        self.clear_login_inputs()
        self.setWindowTitle('Create Account')
        self.stack.setCurrentWidget(self.register_page)

    def show_login_page(self):
        self.clear_inputs()
        self.setWindowTitle('Log in')
        self.stack.setCurrentWidget(self.login_page)

    def get_inputs(self):
        return {'name': self.name_input.text(), 'password': self.password_input.text(),
                'confirm': self.confirm_input.text(), 'key': self.key_input.text()}

    def get_login_inputs(self):
        return {'username': self.username_input.text(), 'password': self.login_password_input.text()}

    def toggle_password_visibility(self, checked):
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        self.password_input.setEchoMode(mode)
        self.confirm_input.setEchoMode(mode)

    def clear_inputs(self):
        for entry in (self.name_input, self.password_input, self.confirm_input, self.key_input):
            entry.clear()
        self.show_password_check.setChecked(False)

    def clear_login_inputs(self):
        self.username_input.clear()
        self.login_password_input.clear()
        self.login_show_password.setChecked(False)

    def show_error(self, message):
        QMessageBox.warning(self, 'Error', message)

    def show_success(self, message):
        QMessageBox.information(self, 'Success', message)


class CustomerEditDialog(QDialog):
    def __init__(self, customer_id, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Edit Customer')
        self.setMinimumWidth(400)
        layout = QFormLayout(self)
        self.fields = {}
        self.customer_id = QLineEdit(str(customer_id))
        self.customer_id.setReadOnly(True)
        layout.addRow('Customer ID', self.customer_id)
        for field in ['name', 'surname', 'city', 'email', 'phone', 'password']:
            entry = QLineEdit()
            if field == 'password':
                entry.setEchoMode(QLineEdit.EchoMode.Password)
                entry.setPlaceholderText('Leave blank to keep current password')
            self.fields[field] = entry
            layout.addRow(field.capitalize(), entry)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def set_values(self, values):
        for field, widget in self.fields.items():
            if field != 'password':
                widget.setText(str(values.get(field, '')))

    def get_inputs(self):
        return {field: widget.text() for field, widget in self.fields.items()}


class DashboardView(QWidget):
    # PLACEHOLDERS: Controller connects to these signals.
    page_requested = pyqtSignal(str)
    search_requested = pyqtSignal(str, str, str)
    edit_customer_requested = pyqtSignal(str)
    save_customer_requested = pyqtSignal(str, dict)
    action_requested = pyqtSignal(str)
    logout_requested = pyqtSignal()

    def __init__(self, role, username='', scope=''):
        super().__init__()
        self.setWindowTitle(f'Bank CRM - {role}')
        self.resize(1100, 680)
        self.setMinimumSize(850, 500)
        self.tables = {}
        self.pages = {}
        self.edit_button = None
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        header = QHBoxLayout()
        heading = QLabel(f'{role} Dashboard')
        heading.setStyleSheet('font-size: 25px; font-weight: bold;')
        header.addWidget(heading)
        header.addStretch()
        header.addWidget(QLabel(username))
        logout = QPushButton('Log out')
        logout.clicked.connect(lambda: self.logout_requested.emit())
        header.addWidget(logout)
        root.addLayout(header)
        root.addWidget(QLabel(scope))
        body = QHBoxLayout()
        sidebar = QVBoxLayout()
        self.stack = QStackedWidget()
        self.sidebar = sidebar
        sidebar.addStretch()
        body.addLayout(sidebar)
        body.addWidget(self.stack, 1)
        root.addLayout(body, 1)
        self.setStyleSheet('QPushButton { padding: 7px; } QLineEdit { padding: 6px; }')

    def add_pages(self, menus):
        for key, label, page in menus:
            self.pages[key] = self.stack.addWidget(page)
            button = QPushButton(label)
            button.setMinimumHeight(40)
            button.setMinimumWidth(175)
            button.clicked.connect(lambda checked=False, k=key: self.show_page(k))
            self.sidebar.insertWidget(self.sidebar.count() - 1, button)

    def show_page(self, key):
        self.stack.setCurrentIndex(self.pages[key])
        self.page_requested.emit(key)

    def make_table_page(self, key, title, columns, filters=(), actions=()):
        page = QWidget()
        layout = QVBoxLayout(page)
        label = QLabel(title)
        label.setStyleSheet('font-size: 20px; font-weight: bold;')
        layout.addWidget(label)
        toolbar = QHBoxLayout()
        search = QLineEdit()
        search.setPlaceholderText('Search records...')
        filter_box = QComboBox()
        filter_box.addItems(['All'] + list(filters))
        search_btn = QPushButton('Search / Filter')
        search_btn.clicked.connect(lambda: self.search_requested.emit(
            key, search.text(), filter_box.currentText()))
        search.returnPressed.connect(search_btn.click)
        toolbar.addWidget(search, 1)
        toolbar.addWidget(filter_box)
        toolbar.addWidget(search_btn)
        layout.addLayout(toolbar)
        table = QTableWidget(0, len(columns))
        table.setHorizontalHeaderLabels(columns)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setSortingEnabled(True)
        self.tables[key] = table
        layout.addWidget(table, 1)
        buttons = QHBoxLayout()
        for action, text in actions:
            button = QPushButton(text)
            button.clicked.connect(lambda checked=False, a=action: self.action_requested.emit(a))
            buttons.addWidget(button)
        buttons.addStretch()
        layout.addLayout(buttons)
        return page

    def customer_page(self, editable=False, admin=False):
        actions = [('create_customer', 'Add Customer'), ('create_card', 'Add Card')] if admin else []
        page = self.make_table_page('customers', 'Customers', CUSTOMER_COLUMNS, actions=actions)
        if editable:
            self.edit_button = QPushButton('Edit Selected Customer')
            self.edit_button.setEnabled(False)
            self.edit_button.clicked.connect(self.request_customer_edit)
            page.layout().addWidget(self.edit_button)
            self.tables['customers'].itemSelectionChanged.connect(
                lambda: self.set_customer_editable(False))
            self.tables['customers'].itemSelectionChanged.connect(
                lambda: self.action_requested.emit('customer_selection_changed'))
        return page

    def transaction_page(self, editable=False, admin=False):
        actions = []
        if editable:
            actions.append(('edit_transaction', 'Edit Selected Transaction'))
        if admin:
            actions.append(('create_invoice', 'Add Invoice'))
        return self.make_table_page('transactions', 'Transactions', TRANSACTION_COLUMNS,
                                    ['Shopping', 'Transfer', 'Withdrawal', 'Deposit'], actions)

    def statistics_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        for key, title, columns in [
            ('city_transactions', 'Transactions per City', ['City', 'Transactions']),
            ('city_balances', 'Balance per City', ['City', 'Balance']),
            ('transaction_types', 'Transactions by Type', ['Type', 'Count'])
        ]:
            layout.addWidget(QLabel(title))
            table = QTableWidget(0, 2)
            table.setHorizontalHeaderLabels(columns)
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            self.tables[key] = table
            layout.addWidget(table)
        return page

    def profile_page(self):
        page = QWidget()
        form = QFormLayout(page)
        self.profile_labels = {}
        for field in ['Customer ID', 'Name', 'Surname', 'City', 'Email', 'Phone', 'Balance']:
            label = QLabel('—')
            self.profile_labels[field] = label
            form.addRow(field, label)
        return page

    def balance_page(self):
        return self.make_table_page('balances', 'Customer Balances', ['Customer ID', 'Name', 'Balance'],
                                    actions=[('calculate_balances', 'Calculate Balances'),
                                             ('apply_interest', 'Apply Monthly Interest')])

    def tools_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        for action, label in [('generate_customers', 'Generate Fake Customers'),
                              ('generate_transactions', 'Generate Fake Transactions'),
                              ('predict_negative_balance', 'Predict Negative Balance'),
                              ('predict_negative_count', 'Predict Negative Balance Count'),
                              ('predict_fraud', 'Predict Fraud')]:
            button = QPushButton(label)
            button.clicked.connect(lambda checked=False, a=action: self.action_requested.emit(a))
            layout.addWidget(button)
        self.tools_result = QLabel('No result available')
        layout.addWidget(self.tools_result)
        layout.addStretch()
        return page

    # Public View methods used by the Controller.
    def set_rows(self, key, rows):
        table = self.tables[key]
        table.setSortingEnabled(False)
        table.clearContents()
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                item = QTableWidgetItem()
                item.setData(Qt.ItemDataRole.DisplayRole, value if isinstance(value, (int, float)) else str(value))
                table.setItem(r, c, item)
        table.setSortingEnabled(True)

    def selected_id(self, key, column=0):
        table = self.tables[key]
        row = table.currentRow()
        if row < 0 or not table.selectionModel().selectedRows():
            return None
        item = table.item(row, column)
        return item.text() if item else None

    def set_customer_editable(self, allowed):
        if self.edit_button is not None:
            self.edit_button.setEnabled(bool(allowed) and self.selected_id('customers') is not None)

    def request_customer_edit(self):
        customer_id = self.selected_id('customers')
        if customer_id is not None:
            self.edit_customer_requested.emit(customer_id)

    def show_customer_editor(self, customer_id, values):
        dialog = CustomerEditDialog(customer_id, self)
        dialog.set_values(values)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.save_customer_requested.emit(customer_id, dialog.get_inputs())

    def set_profile(self, values):
        for field, label in self.profile_labels.items():
            label.setText(str(values.get(field, '—')))

    def set_tools_result(self, message):
        self.tools_result.setText(str(message))

    def show_error(self, message):
        QMessageBox.warning(self, 'Error', message)

    def show_success(self, message):
        QMessageBox.information(self, 'Success', message)


class AdminView(DashboardView):
    def __init__(self, username=''):
        # Initialise QWidget before constructing child widgets.
        super().__init__('Admin', username, 'Full access')
        self.add_pages([
            ('customers', 'Customers', self.customer_page(True, True)),
            ('transactions', 'Transactions', self.transaction_page(True, True)),
            ('cards', 'Cards', self.make_table_page('cards', 'Cards', ['Card Number', 'Customer ID', 'Card Type'], actions=[('create_card', 'Add Card'), ('edit_card', 'Edit Selected Card')])),
            ('users', 'Users', self.make_table_page('users', 'Users', ['Username', 'Role'],
                                                   actions=[('create_user', 'Add User'), ('edit_user', 'Edit Selected User')])),
            ('statistics', 'Statistics', self.statistics_page()),
            ('balances', 'Balances & Interest', self.balance_page()),
            ('tools', 'Admin Tools', self.tools_page())])


class CityDirectorView(DashboardView):
    def __init__(self, username='', city=''):
        super().__init__('City Director', username, f'Assigned region: {city}')
        self.add_pages([
            ('customers', 'Regional Customers', self.customer_page(True)),
            ('transactions', 'Regional Transactions', self.transaction_page(True)),
            ('statistics', 'Regional Statistics', self.statistics_page())])


class ManagerView(DashboardView):
    def __init__(self, username=''):
        super().__init__('Manager', username, 'View all; edit assigned customers only')
        self.add_pages([
            ('customers', 'Customers', self.customer_page(True)),
            ('transactions', 'Transactions', self.transaction_page()),
            ('statistics', 'Statistics', self.statistics_page())])


class CustomerView(DashboardView):
    def __init__(self, username=''):
        super().__init__('Customer', username, 'Read-only personal information')
        self.add_pages([
            ('profile', 'My Profile', self.profile_page()),
            ('cards', 'My Cards', self.make_table_page('cards', 'My Cards', ['Card Number', 'Card Type'])),
            ('transactions', 'My Transactions', self.transaction_page())])


# Standalone UI testing only. Role arguments bypass authentication for UI testing.
# Production startup must use the Controller, not this test entry point.
if __name__ == '__main__':
    app = QApplication(sys.argv)
    role = sys.argv[1].lower() if len(sys.argv) > 1 else 'register'
    views = {'register': MainView, 'login': MainView, 'admin': AdminView,
             'director': CityDirectorView, 'manager': ManagerView, 'customer': CustomerView}
    if role not in views:
        sys.exit('Choose register, login, admin, director, manager or customer.')
    view = views[role]()
    if role == 'login':
        view.show_login_page()
    view.show()
    sys.exit(app.exec())
