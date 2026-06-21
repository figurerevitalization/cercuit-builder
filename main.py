import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from gui.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    
    app.setWindowIcon(QIcon("app_icon.png"))
    
    # Premium Dark Theme QSS
    dark_stylesheet = """
    QMainWindow {
        background-color: #1e1e1e;
    }
    QWidget {
        background-color: #1e1e1e;
        color: #d4d4d4;
        font-family: 'Segoe UI', Arial, sans-serif;
    }
    QMenuBar {
        background-color: #2d2d2d;
        color: #d4d4d4;
        border-bottom: 1px solid #3d3d3d;
    }
    QMenuBar::item {
        spacing: 3px;
        padding: 5px 10px;
        background: transparent;
        border-radius: 4px;
    }
    QMenuBar::item:selected {
        background: #3d3d3d;
    }
    QMenu {
        background-color: #2d2d2d;
        border: 1px solid #3d3d3d;
        padding: 5px;
    }
    QMenu::item {
        padding: 5px 20px;
    }
    QMenu::item:selected {
        background-color: #007acc;
        color: white;
        border-radius: 4px;
    }
    QToolBar {
        background-color: #252526;
        border: none;
        padding: 5px;
        spacing: 10px;
        border-bottom: 1px solid #333333;
    }
    QDockWidget {
        titlebar-close-icon: url(close.png);
        titlebar-normal-icon: url(float.png);
        font-weight: bold;
        color: #cccccc;
    }
    QDockWidget::title {
        background: #252526;
        padding: 6px;
        text-align: center;
        border-bottom: 1px solid #333333;
    }
    QTableWidget {
        background-color: #1e1e1e;
        alternate-background-color: #252526;
        color: #d4d4d4;
        gridline-color: #3d3d3d;
        border: none;
        selection-background-color: #062f4a;
    }
    QHeaderView::section {
        background-color: #2d2d2d;
        color: #cccccc;
        padding: 4px;
        border: 1px solid #3d3d3d;
        font-weight: bold;
    }
    QLineEdit {
        background-color: #3c3c3c;
        color: #d4d4d4;
        border: 1px solid #555555;
        padding: 6px;
        border-radius: 4px;
    }
    QLineEdit:focus {
        border: 1px solid #007acc;
    }
    QPushButton {
        background-color: #0e639c;
        color: white;
        border: none;
        padding: 8px 16px;
        border-radius: 4px;
        font-weight: bold;
    }
    QPushButton:hover {
        background-color: #1177bb;
    }
    QPushButton:pressed {
        background-color: #094771;
    }
    QScrollBar:vertical {
        border: none;
        background: #1e1e1e;
        width: 14px;
        margin: 0px;
    }
    QScrollBar::handle:vertical {
        background: #424242;
        min-height: 20px;
        border-radius: 7px;
        margin: 2px;
    }
    QScrollBar::handle:vertical:hover {
        background: #4f4f4f;
    }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
        height: 0px;
    }
    QGraphicsView {
        background-color: #1e1e1e;
        border: none;
    }
    """
    app.setStyleSheet(dark_stylesheet)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
