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
        从识别结果中提取金额数字（三层策略，共识确认）
        1. 高置信：关键词(金额/合计/总计/应收等) + 数字，或 ¥/￥符号、元后缀
        2. 中置信：两位小数纯数字（xxx.xx）
        3. 兜底：纯数字（整数），取区域内最大数字（金额通常是最大）
        整数按元处理（123 → 123.0）
        """
        if not results:
            return None

        # ── 第一层：高置信（关键词 + 符号 + 单位）──
        high_patterns = [
            # 关键词 + 数字（金额：123.00 / 合计 123 / 应收123.5）
            r'(?:金额|合计|总计|应收|应付|实收|收款|消费|应付|小计|总计)[:：]?\s*[¥￥]?\s*(\d{1,10}(?:,\d{3})*(?:\.\d{1,2})?)',
            # ¥/￥ 符号 + 数字
            r'[¥￥]\s*(\d{1,10}(?:,\d{3})*(?:\.\d{1,2})?)',
            # 数字 + 元
            r'(\d{1,10}(?:,\d{3})*\.\d{2})\s*元',
            r'(\d{1,10}(?:,\d{3})*)\s*元',
        ]
        for r in sorted(results, key=lambda x: x['confidence'], reverse=True):
            for pattern in high_patterns:
                m = re.search(pattern, r['text'])
                if m:
                    try:
                        return float(m.group(1).replace(',', ''))
                    except ValueError:
                        continue

        # ── 第二层：两位小数纯数字（xxx.xx）──
        for r in sorted(results, key=lambda x: x['confidence'], reverse=True):
            m = re.search(r'(\d{1,10}(?:,\d{3})*\.\d{2})', r['text'])
            if m:
                try:
                    return float(m.group(1).replace(',', ''))
                except ValueError:
                    continue

        # ── 第三层：纯数字兜底，取最大 ──
        candidates = []
        for r in results:
            for m in re.findall(r'\d{1,10}(?:,\d{3})*', r['text']):
                try:
                    v = float(m.replace(',', ''))
                    if 0 < v < 99999999:
                        candidates.append(v)
                except ValueError:
                    continue
        if candidates:
            return max(candidates)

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
