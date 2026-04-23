"""轻量 ULID 实现 (无外部依赖).

ULID = 128-bit 全局唯一值:
  前 48 bit = 毫秒级时间戳 (UTC)  -> 支持按时间字典序排序
  后 80 bit = 加密随机 (secrets)  -> 同毫秒内碰撞概率 ~ 2^-80

Crockford Base32 编码 26 字符, 去除易混淆字符 (I/L/O/U).
用途: 项目编号 (NF- + ULID), 需要跨本地部署全局唯一, 作上级云平台接入标识.
"""
import secrets
import time

_CROCKFORD = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'  # Crockford Base32 alphabet (no I/L/O/U)


def ulid() -> str:
    """返回 26 字符 ULID 字符串."""
    ts_ms = int(time.time() * 1000) & ((1 << 48) - 1)
    rand = secrets.randbits(80)
    value = (ts_ms << 80) | rand  # 128 bit 整型
    chars = []
    for _ in range(26):
        chars.append(_CROCKFORD[value & 0x1F])
        value >>= 5
    return ''.join(reversed(chars))


def project_code() -> str:
    """项目编号: NF- + 26 字符 ULID, 共 29 字符."""
    return 'NF-' + ulid()
