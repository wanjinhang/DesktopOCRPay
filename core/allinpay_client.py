import json
import logging
import time
import uuid

import requests

from utils.config import AppConfig
from utils.crypto_utils import build_signed_params

logger = logging.getLogger(__name__)

# 通联收银宝 API 地址
API_HOST = {
    "sandbox": "https://syb-test.allinpay.com",
    "production": "https://vsp.allinpay.com",
}


class AllinpayClient:
    """通联收银宝 API 客户端"""

    def __init__(self):
        cfg = AppConfig()
        self.cus_id = cfg.get('allinpay', 'cus_id')
        self.app_id = cfg.get('allinpay', 'app_id')
        self.md5_key = cfg.get('allinpay', 'md5_key')
        env = cfg.get('allinpay', 'environment', default='sandbox')
        host = API_HOST.get(env, API_HOST['sandbox'])
        self.base_url = cfg.get('allinpay', 'api_base_url') or host

    def _post(self, path: str, req_body: dict) -> dict:
        """通用POST请求（form-urlencoded + 签名 + 重试）"""
        # 注入公共参数
        req_body = dict(req_body)
        req_body.setdefault('cusid', self.cus_id)
        req_body.setdefault('appid', self.app_id)
        req_body.setdefault('version', '11')

        params = build_signed_params(req_body, self.md5_key)
        url = f"{self.base_url}{path}"

        for attempt in range(3):
            try:
                resp = requests.post(url, data=params, timeout=30)
                logger.info(f"通联API {path} 状态码: {resp.status_code}")
                try:
                    result = resp.json()
                    logger.info(f"通联API {path} 响应: {json.dumps(result, ensure_ascii=False)[:500]}")
                    return result
                except json.JSONDecodeError as e:
                    logger.error(f"通联API {path} 响应解析失败: {resp.text[:500]}")
                    return {"error": f"API响应JSON解析失败", "retcode": "PARSE_ERROR"}
            except requests.RequestException as e:
                logger.warning(f"通联API {path} 网络请求失败(尝试{attempt + 1}/3): {e}")
                if attempt < 2:
                    time.sleep(2)
                    continue
                return {"error": f"网络请求失败: {str(e)}", "retcode": "NET_ERROR"}
        return {"error": "请求失败", "retcode": "UNKNOWN"}

    @staticmethod
    def gen_req_sn(prefix: str = "OCR") -> str:
        """生成商户交易单号（唯一）"""
        return f"{prefix}{time.strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:8].upper()}"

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
            "reqsn": req_sn,
            "trxamt": str(trx_amt),
            "authcode": auth_code,
            "body": body,
            "remark": remark,
            "terminfo": term_info,
        }
        if notify_url:
            req_body["notify_url"] = notify_url
        return self._post("/apiweb/unitorder/scanqrpay", req_body)

    def query_order(self, req_sn: str = "", trx_id: str = "") -> dict:
        """统一交易查询"""
        req_body = {}
        if req_sn:
            req_body["reqsn"] = req_sn
        if trx_id:
            req_body["trxid"] = trx_id
        return self._post("/apiweb/tranx/query", req_body)

    def cancel_order(self, req_sn: str, old_req_sn: str = "",
                     old_trx_id: str = "", trx_amt: int = 0) -> dict:
        """
        当日全额撤销 - TranxCancelRequest
        :param req_sn: 新撤销单号（商户唯一）
        :param old_req_sn: 原交易商户单号（与old_trx_id二选一）
        :param old_trx_id: 原交易通联流水（优先）
        :param trx_amt: 原交易金额（单位：分）
        """
        req_body = {
            "reqsn": req_sn,
            "trxamt": str(trx_amt),
        }
        if old_trx_id:
            req_body["oldtrxid"] = old_trx_id
        elif old_req_sn:
            req_body["oldreqsn"] = old_req_sn
        return self._post("/apiweb/tranx/cancel", req_body)

    def refund_order(self, req_sn: str, old_req_sn: str = "",
                     old_trx_id: str = "", refund_amt: int = 0,
                     remark: str = "") -> dict:
        """
        退货（部分退款/隔日退款） - TranxRefundRequest
        :param req_sn: 新退款单号（商户唯一）
        :param old_req_sn: 原交易商户单号（与old_trx_id二选一）
        :param old_trx_id: 原交易通联流水（优先）
        :param refund_amt: 退款金额（单位：分）
        :param remark: 退款备注
        """
        req_body = {
            "reqsn": req_sn,
            "trxamt": str(refund_amt),
        }
        if old_trx_id:
            req_body["oldtrxid"] = old_trx_id
        elif old_req_sn:
            req_body["oldreqsn"] = old_req_sn
        if remark:
            req_body["remark"] = remark
        return self._post("/apiweb/tranx/refund", req_body)
