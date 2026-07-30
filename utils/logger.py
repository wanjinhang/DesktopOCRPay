import os
import logging
from logging.handlers import RotatingFileHandler


def setup_logger(name="ocrpay", log_dir="logs"):
    """初始化日志记录器，按文件大小轮转"""
    log_path = os.path.join(os.path.dirname(__file__), '..', log_dir)
    os.makedirs(log_path, exist_ok=True)
    log_file = os.path.join(log_path, f"{name}.log")

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # 文件处理器（轮转，最大5MB，保留3个备份）
    handler = RotatingFileHandler(
        log_file, maxBytes=5 * 1024 * 1024, backupCount=3,
        encoding='utf-8'
    )
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)
    # 避免重复添加handler
    if not logger.handlers:
        logger.addHandler(handler)

    return logger
