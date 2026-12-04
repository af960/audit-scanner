import sys
from PySide6.QtWidgets import QApplication
from src.audit_scanner.ui.main_window import AuditApp

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = AuditApp()
    window.show()
    sys.exit(app.exec())