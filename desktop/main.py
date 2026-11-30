"""Minimal Windows-compatible client for the initial authentication API."""
import sys
import httpx
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import QApplication, QFormLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget, QLabel

class LoginThread(QThread):
    done = Signal(str)
    def __init__(self, url, username, password):
        super().__init__()
        self.url, self.username, self.password = url, username, password
    def run(self):
        try:
            with httpx.Client(base_url=self.url.rstrip('/'), timeout=10) as client:
                response = client.post('/auth/login', json={'username': self.username, 'password': self.password})
                response.raise_for_status()
                profile = client.get('/auth/me', headers={'Authorization': 'Bearer ' + response.json()['access_token']})
                profile.raise_for_status()
                self.done.emit('ورود موفق: ' + profile.json()['username'] + ' (' + profile.json()['role'] + ')')
        except (httpx.HTTPError, ValueError):
            self.done.emit('ورود ناموفق است؛ اتصال، نشانی سرور و اطلاعات ورود را بررسی کنید.')

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('NOVIN INTELLIGENCE')
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('NOVIN INTELLIGENCE | ورود'))
        form = QFormLayout()
        self.server = QLineEdit('http://127.0.0.1:8000')
        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        for label, widget in [('نشانی سرور', self.server), ('نام کاربری', self.username), ('رمز عبور', self.password)]:
            form.addRow(label, widget)
        layout.addLayout(form)
        self.button = QPushButton('ورود')
        self.button.clicked.connect(self.login)
        layout.addWidget(self.button)
        self.message = QLabel('برای سرور واقعی از HTTPS استفاده کنید.')
        layout.addWidget(self.message)
        self.resize(450, 240)
    def login(self):
        url = self.server.text().strip()
        if not (url.startswith('https://') or url.startswith('http://127.0.0.1:') or url.startswith('http://localhost:')):
            self.message.setText('برای ارتباط با سرور از HTTPS استفاده کنید.')
            return
        self.button.setEnabled(False)
        self.worker = LoginThread(url, self.username.text(), self.password.text())
        self.worker.done.connect(self.finished_login)
        self.worker.start()
    def finished_login(self, message):
        self.password.clear()
        self.message.setText(message)
        self.button.setEnabled(True)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = Window()
    window.show()
    sys.exit(app.exec())
