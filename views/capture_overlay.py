from PyQt5.QtWidgets import QWidget, QApplication
from PyQt5.QtCore import Qt, QRect, QTimer
from PyQt5.QtGui import QPainter, QColor, QPen, QPixmap, QScreen
import os


class CaptureOverlay(QWidget):
    """全屏半透明截图选区控件"""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.CrossCursor)
        self.showFullScreen()

        self.start_pos = None
        self.end_pos = None
        self.is_drawing = False
        self.capture_path = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 半透明遮罩
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))

        if self.start_pos and self.end_pos:
            rect = QRect(self.start_pos, self.end_pos).normalized()
            # 清除选区遮罩（透明区域露出屏幕内容）
            painter.setCompositionMode(QPainter.CompositionMode_Clear)
            painter.fillRect(rect, QColor(0, 0, 0, 0))
            painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

            # 选区边框（蓝色）
            painter.setPen(QPen(QColor(0, 120, 255), 2))
            painter.drawRect(rect)

            # 显示选区尺寸
            painter.setPen(QColor(255, 255, 255))
            info = f"{rect.width()} × {rect.height()}"
            painter.drawText(rect.x() + 4, rect.y() - 12, info)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.start_pos = event.pos()
            self.end_pos = event.pos()
            self.is_drawing = True
            self.update()

    def mouseMoveEvent(self, event):
        if self.is_drawing:
            self.end_pos = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.end_pos = event.pos()
            self.is_drawing = False
            self.capture_selection()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.capture_path = None
            self.close()

    def capture_selection(self):
        """截取选区内屏幕内容"""
        if not self.start_pos or not self.end_pos:
            self.capture_path = None
            self.close()
            return

        rect = QRect(self.start_pos, self.end_pos).normalized()
        screen = QApplication.primaryScreen()
        screenshot = screen.grabWindow(0,
                                       rect.x(), rect.y(),
                                       rect.width(), rect.height())

        temp_dir = os.path.join(os.path.dirname(__file__), '..', 'temp')
        os.makedirs(temp_dir, exist_ok=True)
        save_path = os.path.join(temp_dir, 'capture.png')
        screenshot.save(save_path, 'PNG')
        self.capture_path = save_path
        self.close()


class RegionSelector(QWidget):
    """全屏选区控件——返回矩形坐标，不保存文件"""

    def __init__(self, callback=None):
        """callback(rect: QRect) — 选区确定后回调"""
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.CrossCursor)
        self.showFullScreen()

        self.start_pos = None
        self.end_pos = None
        self.is_drawing = False
        self.callback = callback

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))
        if self.start_pos and self.end_pos:
            rect = QRect(self.start_pos, self.end_pos).normalized()
            painter.setCompositionMode(QPainter.CompositionMode_Clear)
            painter.fillRect(rect, QColor(0, 0, 0, 0))
            painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
            painter.setPen(QPen(QColor(0, 200, 80), 3))  # 绿色边框
            painter.drawRect(rect)
            painter.setPen(QColor(255, 255, 255))
            info = f"监控区域: {rect.width()} × {rect.height()}  (x={rect.x()}, y={rect.y()})"
            painter.drawText(rect.x() + 4, rect.y() - 12, info)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.start_pos = event.pos()
            self.end_pos = event.pos()
            self.is_drawing = True
            self.update()

    def mouseMoveEvent(self, event):
        if self.is_drawing:
            self.end_pos = event.pos()
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.end_pos = event.pos()
            self.is_drawing = False
            rect = QRect(self.start_pos, self.end_pos).normalized()
            if self.callback:
                self.callback(rect)
            self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
