"""Test OCR engine amount extraction (static methods only, no PaddleOCR loading)."""
import sys
import os

# Ensure project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.ocr_engine import OCREngine


def test_extract_amount_yen_symbol():
    """¥100.00 → 100.0"""
    results = [{"text": "¥100.00", "confidence": 0.95, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]}]
    result = OCREngine.extract_amount(results)
    assert result == 100.0, f"Expected 100.0, got {result}"
    print("PASS: test_extract_amount_yen_symbol")


def test_extract_amount_yuan_suffix():
    """50.00元 → 50.0"""
    results = [{"text": "50.00元", "confidence": 0.90, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]}]
    result = OCREngine.extract_amount(results)
    assert result == 50.0, f"Expected 50.0, got {result}"
    print("PASS: test_extract_amount_yuan_suffix")


def test_extract_amount_with_commas():
    """合计：¥1,234.56 → 1234.56"""
    results = [{"text": "合计：¥1,234.56", "confidence": 0.99, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]}]
    result = OCREngine.extract_amount(results)
    assert result == 1234.56, f"Expected 1234.56, got {result}"
    print("PASS: test_extract_amount_with_commas")


def test_extract_amount_no_match():
    """Non-amount text → None"""
    results = [{"text": "Hello World", "confidence": 0.80, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]}]
    result = OCREngine.extract_amount(results)
    assert result is None, f"Expected None, got {result}"
    print("PASS: test_extract_amount_no_match")


def test_extract_amount_confidence_priority():
    """Higher confidence result wins"""
    results = [
        {"text": "¥200.00", "confidence": 0.60, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]},
        {"text": "¥100.00", "confidence": 0.95, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]},
    ]
    result = OCREngine.extract_amount(results)
    # Second result (higher confidence) should win
    assert result == 100.0, f"Expected 100.0 (higher confidence), got {result}"
    print("PASS: test_extract_amount_confidence_priority")


def test_extract_all_amounts():
    """Extract multiple amounts sorted descending"""
    results = [
        {"text": "金额: ¥100.00", "confidence": 0.95, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]},
        {"text": "小计: ¥50.00", "confidence": 0.90, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]},
        {"text": "总计: ¥1,234.56", "confidence": 0.98, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]},
    ]
    result = OCREngine.extract_all_amounts(results)
    expected = [1234.56, 100.0, 50.0]
    assert result == expected, f"Expected {expected}, got {result}"
    print("PASS: test_extract_all_amounts")


def test_extract_all_amounts_no_duplicates():
    """Duplicate amounts are deduplicated"""
    results = [
        {"text": "¥100.00", "confidence": 0.95, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]},
        {"text": "¥100.00", "confidence": 0.90, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]},
    ]
    result = OCREngine.extract_all_amounts(results)
    assert result == [100.0], f"Expected [100.0] (deduped), got {result}"
    print("PASS: test_extract_all_amounts_no_duplicates")


def test_extract_amount_empty_list():
    """Empty results list → None"""
    result = OCREngine.extract_amount([])
    assert result is None, f"Expected None, got {result}"
    print("PASS: test_extract_amount_empty_list")


if __name__ == "__main__":
    test_extract_amount_yen_symbol()
    test_extract_amount_yuan_suffix()
    test_extract_amount_with_commas()
    test_extract_amount_no_match()
    test_extract_amount_confidence_priority()
    test_extract_all_amounts()
    test_extract_all_amounts_no_duplicates()
    test_extract_amount_empty_list()
    print("\nAll tests passed!")
