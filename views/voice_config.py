from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QCheckBox, QSlider, QMessageBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from core.voice import VoiceBroadcast
from utils.config import AppConfig


class VoiceConfigDialog(QDialog):
    """语音播报设置对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("语音设置")
        self.setFixedSize(360, 240)
        self.setup_ui()
        self.load_config()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("🔊 语音播报设置")
        title.setFont(QFont("Microsoft YaHei", 14, QFont.Bold))
        layout.addWidget(title)

        self.enable_cb = QCheckBox("启用语音播报")
        layout.addWidget(self.enable_cb)

        layout.addWidget(QLabel("播报音量:"))
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        layout.addWidget(self.volume_slider)

        layout.addWidget(QLabel("播报语速:"))
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(50, 300)
        self.speed_slider.setValue(200)
        layout.addWidget(self.speed_slider)

        btn_row = QHBoxLayout()
        test_btn = QPushButton("🔊 测试语音")
        test_btn.clicked.connect(self.test_voice)
        btn_row.addWidget(test_btn)

        save_btn = QPushButton("💾 保存")
        save_btn.clicked.connect(self.save_config)
        btn_row.addWidget(save_btn)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def load_config(self):
        cfg = AppConfig()
        v = cfg.get('voice')
        if v:
            self.enable_cb.setChecked(v.get('enabled', True))
            self.volume_slider.setValue(v.get('volume', 80))
            self.speed_slider.setValue(v.get('speed', 200))

    def save_config(self):
        cfg = AppConfig()
        cfg.set('voice', value={
            'enabled': self.enable_cb.isChecked(),
            'volume': self.volume_slider.value(),
            'speed': self.speed_slider.value(),
        })
        cfg.save()
        QMessageBox.information(self, "保存成功", "语音设置已保存")
        self.accept()

    def test_voice(self):
        """测试语音播报"""
        VoiceBroadcast.speak("欢迎使用扫码收款助手")
