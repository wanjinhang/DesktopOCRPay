import hashlib
import json
from typing import Optional


def md5_sign(content: str, md5_key: str) -> str:
    """生成通联MD5签名：md5(content + md5_key)，返回32位小写hex"""
    raw = content + md5_key
    return hashlib.md5(raw.encode('utf-8')).hexdigest().lower()


def build_signed_payload(req_body: dict, md5_key: str) -> dict:
    """构建完整请求体（含签名）"""
    content = json.dumps(req_body, ensure_ascii=False, separators=(',', ':'))
    sign = md5_sign(content, md5_key)
    return {
        "reqJson": req_body,
        "sign": sign
    }
