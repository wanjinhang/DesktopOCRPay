from PyQt5.QtCore import QThread, pyqtSignal
from pynput import keyboard
import time


class ScanListener:
    """
    扫码枪输入监听器（全局键盘钩子）
    扫码枪通常模拟键盘输入，以 Enter/回车 结尾
    """

    code_received = pyqtSignal(str)
    timeout_signal = pyqtSignal()

    def __init__(self, timeout=60):
        self.timeout = timeout
        self._buffer = ""
        self._running = True

    def run(self):
        """启动监听（阻塞，需在独立线程中运行）"""
        self._start_time = time.time()

        def on_press(key):
            if not self._running:
                return False

            if time.time() - self._start_time > self.timeout:
                self._running = False
                self.timeout_signal.emit()
                return False

            try:
                if hasattr(key, 'char') and key.char is not None:
                    self._buffer += key.char
                elif key == keyboard.Key.enter:
                    if self._buffer:
                        code = self._buffer.strip()
                        if code:
                            self._buffer = ""
                            self.code_received.emit(code)
                            self._running = False
                            return False
                elif key == keyboard.Key.backspace:
                    self._buffer = self._buffer[:-1]
                elif key == keyboard.Key.esc:
                    self._buffer = ""
                    self._running = False
                    return False
            except Exception:
                pass

        with keyboard.Listener(on_press=on_press) as listener:
            listener.join()
