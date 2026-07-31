import sys
import os
import time
import faulthandler
import traceback

# ── 修复PYTHONPATH污染 ──────────────────────────────────────
# 某些环境（如Hermes终端）会把其他venv的site-packages注入PYTHONPATH，
# 导致本项目venv加载到错误版本的依赖（如protobuf 6.x 与 paddle 2.6 不兼容）。
# 启动时主动清理：只保留当前venv与系统路径。
def _clean_syspath():
    venv_site = os.path.join(sys.prefix, 'Lib', 'site-packages').replace('\\', '/').lower()
    kept = []
    for p in sys.path:
        if not p:
            kept.append(p)
            continue
        p_norm = p.replace('\\', '/').lower()
        # 保留: 空路径、当前venv的site-packages、项目根目录、标准库
        if (p_norm == venv_site
                or 'python311' in p_norm or 'cpython' in p_norm
                or 'win32' in p_norm
                or p_norm.endswith('/venv')
                or 'desktopocrpay' in p_norm
                or 'site-packages' not in p_norm):
            kept.append(p)
        # 其他venv的site-packages（如 hermes-agent）一律丢弃
    sys.path[:] = kept


_clean_syspath()
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

# ── 崩溃日志兜底 ────────────────────────────────────────────
# 任何未捕获异常/原生崩溃都写入 logs/crash.log，避免"闪退无痕"。
_log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
os.makedirs(_log_dir, exist_ok=True)
_crash_log = os.path.join(_log_dir, 'crash.log')
faulthandler.enable(open(_crash_log, 'a'))


def _excepthook(exc_type, exc_value, exc_tb):
    with open(_crash_log, 'a', encoding='utf-8') as f:
        f.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] 未捕获异常:\n")
        traceback.print_exception(exc_type, exc_value, exc_tb, file=f)
    sys.__excepthook__(exc_type, exc_value, exc_tb)


sys.excepthook = _excepthook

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
