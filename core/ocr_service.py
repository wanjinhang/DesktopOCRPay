# -*- coding: utf-8 -*-
"""常驻 OCR 服务线程：引擎在自身线程创建并仅在该线程使用（线程亲和）。

PaddleOCR 推理引擎不是线程安全的——在非创建线程调用会段错误（闪退）。
本服务把引擎生命周期固定在一个线程，所有识别请求排队串行执行，
彻底消除跨线程崩溃。外部通过 submit() 提交图片路径，result_ready 信号回传。

用法：
    svc = OcrService.instance()
    if not svc.isRunning():
        svc.result_ready.connect(callback)
        svc.start()
    svc.submit("/path/to/image.png")
"""
import logging
import threading

from PyQt5.QtCore import QThread, pyqtSignal

from core.ocr_engine import OCREngine

logger = logging.getLogger(__name__)


class OcrService(QThread):
    """常驻 OCR 服务线程（单例）"""

    # (image_path, extra) — extra 为 dict(含 amount/results/all_amounts) 或 str(错误信息)
    result_ready = pyqtSignal(object, object)

    _instance = None

    @classmethod
    def instance(cls) -> "OcrService":
        if cls._instance is None:
            cls._instance = OcrService()
        return cls._instance

    def __init__(self):
        super().__init__()
        self._queue = []          # 待处理图片路径
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._running = True
        self._engine = None
        self._init_error = None

    # ── 主线程调用：提交识别任务 ──
    def submit(self, image_path: str) -> bool:
        """提交识别任务，成功入队返回 True；服务已关闭返回 False"""
        with self._cond:
            if not self._running:
                return False
            self._queue.append(image_path)
            self._cond.notify()
        return True

    def queue_size(self) -> int:
        with self._cond:
            return len(self._queue)

    def shutdown(self):
        """停止服务（等待当前任务完成）"""
        with self._cond:
            self._running = False
            self._cond.notify()

    # ── 服务线程内部：引擎在此线程创建与使用 ──
    def run(self):
        try:
            logger.info("OCR 服务线程启动，加载引擎...")
            self._engine = OCREngine()
            logger.info("OCR 引擎加载完成")
        except Exception as e:
            self._init_error = str(e)
            logger.error(f"OCR 引擎初始化失败: {e}")
            self.result_ready.emit(None, f"引擎初始化失败: {e}")
            return

        while self._running:
            with self._cond:
                while not self._queue and self._running:
                    self._cond.wait()
                if not self._running:
                    break
                image_path = self._queue.pop(0)

            try:
                results = self._engine.recognize(image_path)
                amount = self._engine.extract_amount(results)
                all_amounts = self._engine.extract_all_amounts(results)
                extra = {
                    "amount": amount,
                    "results": results,
                    "all_amounts": all_amounts,
                }
                self.result_ready.emit(image_path, extra)
            except Exception as e:
                logger.error(f"OCR 识别失败 {image_path}: {e}")
                self.result_ready.emit(image_path, str(e))
