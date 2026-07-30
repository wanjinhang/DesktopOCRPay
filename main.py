import sys
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

from PyQt5.QtWidgets import QApplication, QMessageBox
from utils.config import AppConfig
from views.main_window import MainWindow


def validate_config(config) -> list:
    """检查配置完整性，返回缺失项列表"""
    warnings = []
    required_keys = [
        ('allinpay', 'cus_id'),
        ('allinpay', 'app_id'),
        ('allinpay', 'md5_key'),
        ('allinpay', 'api_base_url'),
    ]
    for section, key in required_keys:
        val = config.get(section, key)
        if not val or val.startswith('YOUR_'):
            warnings.append(f"{section}.{key}")
    return warnings


def main():
    config = AppConfig()
    config.load()

    app = QApplication(sys.argv)
    app.setApplicationName("桌面扫码收款助手")

    # 配置校验
    warnings = validate_config(config)
    if warnings:
        msg = "以下配置项未设置（请修改 config.json）：\n" + "\n".join(f"  - {w}" for w in warnings)
        print(msg)  # 也输出到控制台便于调试

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
