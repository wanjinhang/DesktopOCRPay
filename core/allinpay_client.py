import json
import logging
import time

import requests

from utils.config import AppConfig
from utils.crypto_utils import build_signed_payload

logger = logging.getLogger(__name__)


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
                logger.info(f"通联API响应状态码: {resp.status_code}")
                try:
                    result = resp.json()
                    logger.info(f"通联API响应: {json.dumps(result, ensure_ascii=False)[:500]}")
                    return result
                except json.JSONDecodeError as e:
                    logger.error(f"通联API响应JSON解析失败: {e}, 原始内容: {resp.text[:500]}")
                    return {
                        "error": f"API响应JSON解析失败: {str(e)}",
                        "retcode": "PARSE_ERROR",
                        "retmsg": resp.text[:200]
                    }
            except requests.RequestException as e:
                logger.warning(f"通联API网络请求失败(尝试{attempt + 1}/3): {e}")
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
            logger.info(f"通联查询响应状态码: {resp.status_code}")
            try:
                return resp.json()
            except json.JSONDecodeError as e:
                logger.error(f"通联查询响应JSON解析失败: {e}, 原始内容: {resp.text[:500]}")
                return {
                    "error": f"查询响应JSON解析失败: {str(e)}",
                    "retcode": "PARSE_ERROR"
                }
        except requests.RequestException as e:
            logger.error(f"通联查询网络请求失败: {e}")
            return {"error": f"网络请求失败: {str(e)}", "retcode": "NET_ERROR"}

    def cancel_order(self, req_sn: str, old_req_sn: str,
                     trx_amt: int) -> dict:
        """
        当日全额撤销 - TranxCancelRequest
        :param req_sn: 新撤销单号（商户唯一）
        :param old_req_sn: 原交易商户单号
        :param trx_amt: 原交易金额（单位：分）
        """
        req_body = {
            "cusid": self.cus_id,
            "appid": self.app_id,
            "version": "11",
            "reqsn": req_sn,
            "oldreqsn": old_req_sn,
            "trxamt": str(trx_amt),
        }
        return self._post("/apiweb/tranx/cancel", req_body)

    def refund_order(self, req_sn: str, old_req_sn: str,
                     refund_amt: int, remark: str = "") -> dict:
        """
        退货（部分退款/隔日退款） - TranxRefundRequest
        :param req_sn: 新退款单号（商户唯一）
        :param old_req_sn: 原交易商户单号
        :param refund_amt: 退款金额（单位：分）
        :param remark: 退款备注
        """
        req_body = {
            "cusid": self.cus_id,
            "appid": self.app_id,
            "version": "11",
            "reqsn": req_sn,
            "oldreqsn": old_req_sn,
            "trxamt": str(refund_amt),
        }
        if remark:
            req_body["remark"] = remark
        return self._post("/apiweb/tranx/refund", req_body)

    def _post(self, path: str, req_body: dict) -> dict:
        """通用POST请求（含签名+重试+JSON解析）"""
        payload = build_signed_payload(req_body, self.md5_key)
        url = f"{self.base_url}{path}"
        for attempt in range(3):
            try:
                resp = requests.post(url, json=payload, timeout=30)
                logger.info(f"通联API {path} 状态码: {resp.status_code}")
                try:
                    result = resp.json()
                    logger.info(f"通联API {path} 响应: {json.dumps(result, ensure_ascii=False)[:500]}")
                    return result
                except json.JSONDecodeError as e:
                    return {"error": f"API响应JSON解析失败", "retcode": "PARSE_ERROR"}
            except requests.RequestException as e:
                if attempt < 2:
                    time.sleep(2)
                    continue
                return {"error": f"网络请求失败: {str(e)}", "retcode": "NET_ERROR"}
        return {"error": "请求失败", "retcode": "UNKNOWN"}
