from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont


class PayResultDialog(QDialog):
    """支付结果弹窗"""

    def __init__(self, success: bool, amount: float,
                 trx_id: str = "", message: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("支付结果")
        self.setFixedSize(360, 280)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        icon = "✅" if success else "❌"
        title_text = "支付成功" if success else "支付失败"
        title = QLabel(f"{icon}  {title_text}")
        title.setFont(QFont("Microsoft YaHei", 20, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        info_lines = [f"金额: ¥{amount:.2f}"]
        if trx_id:
            info_lines.append(f"流水号: {trx_id}")
        if message:
            info_lines.append(message)

        info = QLabel("\n".join(info_lines))
        info.setFont(QFont("Microsoft YaHei", 12))
        info.setAlignment(Qt.AlignCenter)
        layout.addWidget(info)

        btn = QPushButton("关闭")
        btn.setMinimumHeight(36)
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)
