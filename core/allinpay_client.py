import json
import time

import requests

from utils.config import AppConfig
from utils.crypto_utils import build_signed_payload


class AllinpayClient:
    """通联收银宝 API 客户端"""

    def __init__(self):
        cfg = AppConfig()
        self.cus_id = cfg.get('allinpay', 'cus_id')
        self.app_id = cfg.get('allinpay', 'app_id')
        self.md5_key = cfg.get('allinpay', 'md5_key')
        self.base_url = cfg.get('allinpay', 'api_base_url')

    def scan_qr_pay(self, trx_amt: int, req_sn: str, auth_code: str,
                    body: str = "", remark: str = "", notify_url: str = "",
                    term_info: str = "{}") -> dict:
        """
        统一被扫支付 - UnitOrderScanQrPayRequest
        :param trx_amt: 交易金额（单位：分）
        :param req_sn: 商户交易单号（唯一）
        :param auth_code: 支付授权码（顾客付款码）
        :param body: 订单标题
        :param remark: 备注
        :param notify_url: 异步通知URL
        :param term_info: 终端信息JSON字符串
        """
        req_body = {
            "cusid": self.cus_id,
            "appid": self.app_id,
            "version": "11",
            "reqsn": req_sn,
            "trxamt": str(trx_amt),
            "authcode": auth_code,
            "body": body,
            "remark": remark,
            "terminfo": term_info,
        }
        if notify_url:
            req_body["notify_url"] = notify_url

        payload = build_signed_payload(req_body, self.md5_key)
        url = f"{self.base_url}/apiweb/unitorder/scanqrpay"

        # 最多重试3次
        for attempt in range(3):
            try:
                resp = requests.post(url, json=payload, timeout=30)
                result = resp.json()
                return result
            except requests.RequestException as e:
                if attempt < 2:
                    time.sleep(2)
                    continue
                return {"error": f"网络请求失败: {str(e)}", "retcode": "NET_ERROR"}

    def query_order(self, req_sn: str) -> dict:
        """交易查询"""
        req_body = {
            "cusid": self.cus_id,
            "appid": self.app_id,
            "version": "11",
            "reqsn": req_sn,
        }
        payload = build_signed_payload(req_body, self.md5_key)
        url = f"{self.base_url}/apiweb/unitorder/query"
        try:
            resp = requests.post(url, json=payload, timeout=30)
            return resp.json()
        except requests.RequestException as e:
            return {"error": f"网络请求失败: {str(e)}", "retcode": "NET_ERROR"}
