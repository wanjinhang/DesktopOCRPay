from PyQt5.QtWidgets import QSystemTrayIcon, QMenu, QAction
from PyQt5.QtGui import QIcon
import os


class TrayManager:
    """系统托盘管理器，支持最小化到托盘"""

    def __init__(self, parent_window):
        self.parent = parent_window
        icon_path = os.path.join(os.path.dirname(__file__), '..', 'assets', 'icon.png')
        self.tray = QSystemTrayIcon(QIcon(icon_path), parent_window)
        self.tray.setToolTip("扫码收款助手")

        menu = QMenu()

        show_action = QAction("显示窗口", parent_window)
        show_action.triggered.connect(parent_window.show)
        menu.addAction(show_action)

        capture_action = QAction("截图收款", parent_window)
        capture_action.triggered.connect(parent_window.start_capture)
        menu.addAction(capture_action)

        menu.addSeparator()

        exit_action = QAction("退出", parent_window)
        exit_action.triggered.connect(parent_window.close)
        menu.addAction(exit_action)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.on_activated)

    def on_activated(self, reason):
        """托盘图标被点击"""
        if reason == QSystemTrayIcon.DoubleClick:
            self.parent.show()

    def show(self):
        self.tray.show()

    def hide(self):
        self.tray.hide()

    def show_message(self, title, message, icon=QSystemTrayIcon.Information):
        """显示托盘气泡消息"""
        self.tray.showMessage(title, message, icon, 5000)
