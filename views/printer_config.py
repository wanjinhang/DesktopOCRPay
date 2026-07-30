from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QLineEdit, QComboBox, QMessageBox, QGroupBox, QCheckBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from core.printer import ReceiptPrinter
from utils.config import AppConfig


class PrinterConfigDialog(QDialog):
    """打印机配置对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("打印机设置")
        self.setFixedSize(420, 320)
        self.printer = ReceiptPrinter()
        self.setup_ui()
        self.load_config()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("🖨️ 小票打印机设置")
        title.setFont(QFont("Microsoft YaHei", 14, QFont.Bold))
        layout.addWidget(title)

        # 启用打印
        self.enable_cb = QCheckBox("启用打印小票")
        layout.addWidget(self.enable_cb)

        # 连接方式
        group = QGroupBox("打印机连接")
        glayout = QVBoxLayout(group)

        type_row = QHBoxLayout()
        type_row.addWidget(QLabel("连接方式:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["USB自动", "USB指定", "串口(COM)", "网络"])
        self.type_combo.currentTextChanged.connect(self.on_type_change)
        type_row.addWidget(self.type_combo)
        glayout.addLayout(type_row)

        # USB参数
        self.usb_row = QHBoxLayout()
        self.usb_row.addWidget(QLabel("VID:PID →"))
        self.vid_input = QLineEdit("0x0416")
        self.vid_input.setFixedWidth(80)
        self.usb_row.addWidget(self.vid_input)
        self.usb_row.addWidget(QLabel(":"))
        self.pid_input = QLineEdit("0x5011")
        self.pid_input.setFixedWidth(80)
        self.usb_row.addWidget(self.pid_input)
        glayout.addLayout(self.usb_row)

        # 串口参数
        self.com_row = QHBoxLayout()
        self.com_row.addWidget(QLabel("端口:"))
        self.port_input = QLineEdit("COM1")
        self.port_input.setFixedWidth(100)
        self.com_row.addWidget(self.port_input)
        self.com_row.addWidget(QLabel("波特率:"))
        self.baud_input = QLineEdit("9600")
        self.baud_input.setFixedWidth(80)
        self.com_row.addWidget(self.baud_input)
        glayout.addLayout(self.com_row)
        self.com_row.setVisible(False)

        # 网络参数
        self.net_row = QHBoxLayout()
        self.net_row.addWidget(QLabel("IP:"))
        self.ip_input = QLineEdit("192.168.1.100")
        self.ip_input.setFixedWidth(140)
        self.net_row.addWidget(self.ip_input)
        self.net_row.addWidget(QLabel("端口:"))
        self.net_port_input = QLineEdit("9100")
        self.net_port_input.setFixedWidth(60)
        self.net_row.addWidget(self.net_port_input)
        glayout.addLayout(self.net_row)
        self.net_row.setVisible(False)

        layout.addWidget(group)

        # 商户名称
        layout.addWidget(QLabel("小票商户名称:"))
        self.merchant_input = QLineEdit("扫码收款助手")
        layout.addWidget(self.merchant_input)

        # 按钮
        btn_row = QHBoxLayout()
        test_btn = QPushButton("🖨️ 打印测试")
        test_btn.clicked.connect(self.print_test)
        btn_row.addWidget(test_btn)

        save_btn = QPushButton("💾 保存")
        save_btn.clicked.connect(self.save_config)
        btn_row.addWidget(save_btn)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def on_type_change(self, text):
        self.usb_row.setVisible("USB" in text)
        self.com_row.setVisible("串口" in text)
        self.net_row.setVisible("网络" in text)

    def load_config(self):
        cfg = AppConfig()
        printer = cfg.get('printer')
        if not printer:
            return
        self.enable_cb.setChecked(printer.get('enabled', False))
        self.type_combo.setCurrentText(printer.get('type', 'USB自动'))
        self.vid_input.setText(printer.get('vid', '0x0416'))
        self.pid_input.setText(printer.get('pid', '0x5011'))
        self.port_input.setText(printer.get('port', 'COM1'))
        self.baud_input.setText(str(printer.get('baud', 9600)))
        self.ip_input.setText(printer.get('ip', '192.168.1.100'))
        self.net_port_input.setText(str(printer.get('net_port', 9100)))
        self.merchant_input.setText(printer.get('merchant', '扫码收款助手'))

    def save_config(self):
        cfg = AppConfig()
        cfg.set('printer', value={
            'enabled': self.enable_cb.isChecked(),
            'type': self.type_combo.currentText(),
            'vid': self.vid_input.text(),
            'pid': self.pid_input.text(),
            'port': self.port_input.text(),
            'baud': int(self.baud_input.text() or '9600'),
            'ip': self.ip_input.text(),
            'net_port': int(self.net_port_input.text() or '9100'),
            'merchant': self.merchant_input.text(),
        })
        cfg.save()
        QMessageBox.information(self, "保存成功", "打印机配置已保存")
        self.accept()

    def print_test(self):
        self.save_config()
        p = ReceiptPrinter()
        ok = False
        t = self.type_combo.currentText()
        if 'USB' in t:
            ok = p.connect_usb(self.vid_input.text(), self.pid_input.text())
        elif '串口' in t:
            ok = p.connect_serial(self.port_input.text(), int(self.baud_input.text() or '9600'))
        elif '网络' in t:
            ok = p.connect_network(self.ip_input.text(), int(self.net_port_input.text() or '9100'))
        if ok:
            p.print_receipt(self.merchant_input.text(), 1.00, "TEST", "TEST0001",
                            "2024-01-01 12:00:00", "测试打印")
            p.disconnect()
            QMessageBox.information(self, "成功", "测试小票已发送到打印机")
        else:
            QMessageBox.warning(self, "失败", "无法连接打印机，请检查设置")
