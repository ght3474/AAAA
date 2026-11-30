"""Persian desktop client for authentication and manual brand registry."""
import sys
import httpx
from PySide6.QtCore import Qt, QThread
from PySide6.QtWidgets import (QApplication, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
try:
    from .api_client import ApiClient
except ImportError:
    from api_client import ApiClient

class RequestWorker(QThread):
    def __init__(self, action):
        super().__init__()
        self.action = action
        self.result = None
        self.error = None
    def run(self):
        try:
            self.result = self.action()
        except (httpx.HTTPError, ValueError, KeyError):
            self.error = 'عملیات ناموفق بود؛ اتصال، نشست و اطلاعات ورودی را بررسی کنید.'

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('NOVIN INTELLIGENCE')
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.api = None
        self.worker = None
        self.offset = 0
        self.total = 0
        self.page_size = 50
        layout = QVBoxLayout(self)
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)
        login = QWidget()
        login_layout = QVBoxLayout(login)
        login_layout.addWidget(QLabel('NOVIN INTELLIGENCE | ورود'))
        form = QFormLayout()
        self.server = QLineEdit('http://127.0.0.1:8000')
        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        for label, widget in [('نشانی سرور', self.server), ('نام کاربری', self.username), ('رمز عبور', self.password)]:
            form.addRow(label, widget)
        login_layout.addLayout(form)
        self.login_button = QPushButton('ورود')
        self.login_button.clicked.connect(self.login)
        login_layout.addWidget(self.login_button)
        self.stack.addWidget(login)
        page = QWidget()
        page_layout = QVBoxLayout(page)
        self.profile = QLabel()
        page_layout.addWidget(self.profile)
        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText('جست‌وجوی نام برند')
        self.search_button = QPushButton('جست‌وجو')
        self.search_button.clicked.connect(self.search_brands)
        search_row.addWidget(self.search)
        search_row.addWidget(self.search_button)
        page_layout.addLayout(search_row)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(['نام برند', 'توضیحات'])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        page_layout.addWidget(self.table)
        self.count = QLabel()
        page_layout.addWidget(self.count)
        pager = QHBoxLayout()
        self.previous_button = QPushButton('صفحه قبل')
        self.previous_button.clicked.connect(self.previous_page)
        self.next_button = QPushButton('صفحه بعد')
        self.next_button.clicked.connect(self.next_page)
        pager.addWidget(self.previous_button)
        pager.addWidget(self.next_button)
        page_layout.addLayout(pager)
        create_row = QHBoxLayout()
        self.brand_name = QLineEdit()
        self.brand_name.setPlaceholderText('نام برند جدید')
        self.create_button = QPushButton('ثبت برند')
        self.create_button.clicked.connect(self.create_brand)
        create_row.addWidget(self.brand_name)
        create_row.addWidget(self.create_button)
        page_layout.addLayout(create_row)
        self.refresh_button = QPushButton('تمدید نشست')
        self.refresh_button.clicked.connect(self.refresh_session)
        self.logout_button = QPushButton('خروج')
        self.logout_button.clicked.connect(self.logout)
        page_layout.addWidget(self.refresh_button)
        page_layout.addWidget(self.logout_button)
        self.stack.addWidget(page)
        self.message = QLabel('برای سرور واقعی از HTTPS استفاده کنید.')
        layout.addWidget(self.message)
        self.resize(650, 480)
    def request(self, action, callback):
        self.stack.setEnabled(False)
        self.worker = RequestWorker(action)
        worker = self.worker
        worker.finished.connect(lambda: self.finished(worker.result, worker.error, callback))
        worker.start()
    def finished(self, result, error, callback):
        self.stack.setEnabled(True)
        if error:
            self.message.setText(error)
            if self.api and not self.api.access_token:
                self.stack.setCurrentIndex(0)
        else:
            self.message.setText('')
            callback(result)
    def login(self):
        try:
            api = ApiClient(self.server.text().strip())
        except ValueError:
            self.message.setText('نشانی معتبر HTTPS یا سرور محلی را وارد کنید.')
            return
        self.api = api
        username, password = self.username.text(), self.password.text()
        self.password.clear()
        self.request(lambda: api.login(username, password), self.logged_in)
    def logged_in(self, profile):
        self.profile.setText('کاربر: ' + profile['username'] + ' | بانک برندهای دستی')
        self.create_button.setEnabled(profile['role'] == 'admin')
        self.brand_name.setEnabled(profile['role'] == 'admin')
        self.stack.setCurrentIndex(1)
        self.load_brands()
    def search_brands(self):
        self.offset = 0
        self.load_brands()
    def previous_page(self):
        self.offset = max(0, self.offset - self.page_size)
        self.load_brands()
    def next_page(self):
        if self.offset + self.page_size < self.total:
            self.offset += self.page_size
            self.load_brands()
    def load_brands(self):
        query, offset = self.search.text(), self.offset
        self.request(lambda: self.api.brands(query, limit=self.page_size, offset=offset), self.show_brands)
    def show_brands(self, page):
        self.table.setRowCount(len(page['items']))
        for row, item in enumerate(page['items']):
            for col, value in enumerate((item['name'], item['description'])):
                self.table.setItem(row, col, QTableWidgetItem(value))
        self.total = page['total']
        self.previous_button.setEnabled(self.offset > 0)
        self.next_button.setEnabled(self.offset + len(page['items']) < self.total)
        self.count.setText(f"نمایش {len(page['items'])} مورد از {self.total} مورد")
    def create_brand(self):
        name = self.brand_name.text().strip()
        if not name:
            self.message.setText('نام برند الزامی است.')
            return
        self.request(lambda: self.api.create_brand(name), self.created_brand)
    def created_brand(self, _):
        self.brand_name.clear()
        self.search_brands()
    def refresh_session(self):
        self.request(self.api.refresh, lambda _: self.message.setText('نشست تمدید شد.'))
    def logout(self):
        self.request(self.api.logout, lambda _: self.stack.setCurrentIndex(0))
    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.message.setText('تا پایان درخواست جاری صبر کنید.')
            event.ignore()
        else:
            event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    sys.exit(app.exec())
