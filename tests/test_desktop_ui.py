import os
import pytest
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
except ImportError as exc:
    pytest.skip(f'Qt runtime is unavailable: {exc}', allow_module_level=True)
from desktop.main import Window

def test_login_and_brand_page_widgets():
    app = QApplication.instance() or QApplication([])
    window = Window()
    assert window.layoutDirection() == Qt.LayoutDirection.RightToLeft
    assert window.stack.currentIndex() == 0
    window.show_brands({'items':[{'name':'برند نمونه', 'description':'آزمایش'}], 'total':1})
    assert window.table.item(0, 0).text() == 'برند نمونه'
    window.close()
    app.processEvents()
