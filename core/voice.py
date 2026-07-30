import logging
import threading
from typing import Optional

logger = logging.getLogger(__name__)


class VoiceBroadcast:
    """语音播报模块（Windows SAPI TTS）"""

    _engine = None
    _lock = threading.Lock()

    @classmethod
    def _get_engine(cls):
        """延迟初始化 TTS 引擎"""
        if cls._engine is None:
            try:
                import pyttsx3
                cls._engine = pyttsx3.init()
                # 设置中文语音（如果有）
                voices = cls._engine.getProperty('voices')
                for v in voices:
                    if 'chinese' in v.name.lower() or 'chinese' in v.languages[0].lower():
                        cls._engine.setProperty('voice', v.id)
                        break
                cls._engine.setProperty('rate', 200)  # 语速
                cls._engine.setProperty('volume', 1.0)  # 音量
                logger.info("语音引擎初始化成功")
            except Exception as e:
                logger.error(f"语音引擎初始化失败: {e}")
                cls._engine = None
        return cls._engine

    @classmethod
    def speak(cls, text: str) -> bool:
        """播报文本（非阻塞）"""
        engine = cls._get_engine()
        if engine is None:
            return False
        try:
            with cls._lock:
                engine.say(text)
                engine.runAndWait()
            return True
        except Exception as e:
            logger.error(f"语音播报失败: {e}")
            return False

    @classmethod
    def speak_amount(cls, amount_yuan: float, success: bool = True) -> bool:
        """播报收款金额"""
        if success:
            text = f"收款 {amount_yuan:.2f} 元"
        else:
            text = "收款失败"
        return cls.speak(text)

    @classmethod
    def speak_refund(cls, amount_yuan: float) -> bool:
        """播报退款金额"""
        return cls.speak(f"退款 {amount_yuan:.2f} 元")
