import json
import os
import time
from typing import Optional


class TransactionStore:
    """本地交易记录存储（JSON文件）"""
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, '_loaded'):
            return
        self._loaded = True
        self._path = os.path.join(os.path.dirname(__file__), '..', 'data', 'transactions.json')
        self._transactions = []
        self._load()

    def _load(self):
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        if os.path.exists(self._path):
            with open(self._path, 'r', encoding='utf-8') as f:
                self._transactions = json.load(f)
        else:
            self._transactions = []

    def save(self):
        with open(self._path, 'w', encoding='utf-8') as f:
            json.dump(self._transactions, f, ensure_ascii=False, indent=2)

    def add(self, trx: dict):
        """添加一笔交易记录"""
        self._transactions.insert(0, {
            "req_sn": trx.get("req_sn", ""),
            "trx_id": trx.get("trx_id", ""),
            "amount": trx.get("amount", 0),
            "amount_yuan": trx.get("amount", 0) / 100.0,
            "body": trx.get("body", ""),
            "time": trx.get("time", time.strftime("%Y-%m-%d %H:%M:%S")),
            "status": "success",
            "auth_code_masked": trx.get("auth_code", "")[:6] + "******" if trx.get("auth_code") else "",
        })
        # 只保留最近100笔
        if len(self._transactions) > 100:
            self._transactions = self._transactions[:100]
        self.save()

    def mark_refunded(self, req_sn: str):
        """标记一笔交易已退款"""
        for t in self._transactions:
            if t["req_sn"] == req_sn:
                t["status"] = "refunded"
                t["refund_time"] = time.strftime("%Y-%m-%d %H:%M:%S")
                self.save()
                return True
        return False

    def get_all(self) -> list:
        return self._transactions

    def get_by_req_sn(self, req_sn: str) -> Optional[dict]:
        for t in self._transactions:
            if t["req_sn"] == req_sn:
                return t
        return None
