import hashlib
import json
import random
import string
from typing import Any, Dict, Optional


def random_string(length: int = 16) -> str:
    """生成随机字符串（通联 randomstr 字段）"""
    rule = string.ascii_letters + string.digits
    return ''.join(random.sample(rule, length))


def md5_sign(params: Dict[str, Any], md5_key: str) -> str:
    """
    通联收银宝 MD5 签名（与官方 SDK 一致）

    规则：
    1. 所有非空字段组成 key=value 键值对
    2. 追加 key=<MD5密钥>
    3. 全部按字典序排序（对完整 "k=v" 字符串排序）
    4. 用 & 连接
    5. MD5 加密，输出小写 hex
    """
    signer_items = []
    for k, v in params.items():
        v = '' if v is None else str(v)
        if v:
            signer_items.append(f"{k}={v}")
    # 追加密钥（通联规则：key=密钥参与排序）
    signer_items.append(f"key={md5_key}")
    signer_items.sort()

    str_to_sign = '&'.join(signer_items)
    return hashlib.md5(str_to_sign.encode('utf-8')).hexdigest().lower()


def build_signed_params(req_params: Dict[str, Any], md5_key: str) -> Dict[str, Any]:
    """
    构建带签名的请求参数（form-urlencoded 格式）

    :param req_params: 业务参数（不含 sign）
    :param md5_key: MD5签名密钥
    :return: 原参数 + randomstr + signtype + sign
    """
    params = dict(req_params)
    # 补 randomstr（若未提供）
    if 'randomstr' not in params:
        params['randomstr'] = random_string()
    # 补 signtype
    params['signtype'] = 'MD5'

    sign = md5_sign(params, md5_key)
    params['sign'] = sign
    return params
