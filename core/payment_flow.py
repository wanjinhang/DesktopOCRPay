# -*- coding: utf-8 -*-
"""扫码枪输入监听（pynput 全局键盘钩子）。

扫码枪通常模拟键盘输入：一串字符 + Enter 结尾。
注意：监听逻辑内联在 QThread（QWaitWorker）中，直接用 QThread 自身的
pyqtSignal 回传——不要再造非 QObject 的中间层（pyqtSignal 只在 QObject
子类中可用，否则 connect 会抛 TypeError 导致监听静默失效）。
"""
import time

from PyQt5.QtCore import QThread, pyqtSignal
from pynput import keyboard


class ScanWaitWorker(QThread):
    """后台扫码监听线程（pynput 全局键盘钩子，Enter 结尾）"""

    code_received = pyqtSignal(str)
    timeout_triggered = pyqtSignal()

    def __init__(self, timeout=60):
        super().__init__()
        self.timeout = timeout

    def run(self):
        """阻塞运行；扫码成功/超时/ESC 时退出"""
        buffer = []
        start_time = time.time()
        done = {"flag": False}

        def on_press(key):
            if done["flag"]:
                return False
            try:
                if hasattr(key, 'char') and key.char is not None:
                    buffer.append(key.char)
                elif key == keyboard.Key.enter:
                    code = ''.join(buffer).strip()
                    if code:
                        done["flag"] = True
                        self.code_received.emit(code)
                        return False
                elif key == keyboard.Key.backspace:
                    if buffer:
                        buffer.pop()
                elif key == keyboard.Key.esc:
                    done["flag"] = True
                    return False
            except Exception:
                pass

        with keyboard.Listener(on_press=on_press) as listener:
            # 主循环：监听 + 独立超时检查（即使没有任何按键也会触发超时）
            while listener.running and not done["flag"]:
                if time.time() - start_time > self.timeout:
                    done["flag"] = True
                    self.timeout_triggered.emit()
                    break
                time.sleep(0.2)
            listener.stop()
