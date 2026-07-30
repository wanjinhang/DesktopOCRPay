import re
import os
from paddleocr import PaddleOCR
from utils.config import AppConfig


class OCREngine:
    """PaddleOCR 文字识别引擎，提取金额数字"""

    def __init__(self):
        cfg = AppConfig()
        lang = cfg.get('ocr', 'lang', default='ch')
        use_gpu = cfg.get('ocr', 'use_gpu', default=False)
        self.conf_threshold = cfg.get('ocr', 'confidence_threshold', default=0.7)
        self.ocr = PaddleOCR(
            use_angle_cls=True,
            lang=lang,
            use_gpu=use_gpu,
            show_log=False
        )

    def recognize(self, image_path: str) -> list[dict]:
        """
        识别图片中的所有文字
        返回: [{"text": "xxx", "confidence": 0.99, "box": [[x1,y1],...]}, ...]
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")

        results = self.ocr.ocr(image_path, cls=True)
        parsed = []
        # PaddleOCR 返回嵌套列表: [[[box, (text, conf)], ...], ...]
        for line_group in results:
            if line_group is None:
                continue
            for item in line_group:
                if item is None:
                    continue
                box, (text, confidence) = item[0], item[1]
                if confidence >= self.conf_threshold:
                    parsed.append({
                        "text": text.strip(),
                        "confidence": round(float(confidence), 4),
                        "box": [[int(x), int(y)] for x, y in box]
                    })
        return parsed

    @staticmethod
    def extract_amount(results: list[dict]) -> float | None:
        """
        从识别结果中提取金额数字
        匹配优先级：
        1. ¥/￥ 符号 + 数字（如 ¥100.00）
        2. 数字 + 元（如 100.00元）
        3. 纯数字（取最大的）
        """
        amount_patterns = [
            r'[¥￥]\s*(\d{1,8}(?:,\d{3})*\.\d{2})',
            r'(\d{1,8}(?:,\d{3})*\.\d{2})\s*元',
            r'[¥￥]\s*(\d{1,10}(?:,\d{3})*)',
            r'(\d{1,10}(?:,\d{3})*)\s*元',
        ]

        results_sorted = sorted(results, key=lambda x: x['confidence'], reverse=True)

        for r in results_sorted:
            text = r['text']
            for pattern in amount_patterns:
                match = re.search(pattern, text)
                if match:
                    amount_str = match.group(1).replace(',', '')
                    try:
                        return float(amount_str)
                    except ValueError:
                        continue
        return None

    @staticmethod
    def extract_all_amounts(results: list[dict]) -> list[float]:
        """提取所有可能的金额，用于多金额选择"""
        amounts = set()
        pattern = r'(\d{1,8}(?:,\d{3})*\.?\d{0,2})'
        for r in results:
            matches = re.findall(pattern, r['text'])
            for m in matches:
                try:
                    val = float(m.replace(',', ''))
                    if val > 0 and val < 99999999:
                        amounts.add(val)
                except ValueError:
                    continue
        return sorted(amounts, reverse=True)
