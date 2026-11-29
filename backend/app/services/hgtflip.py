"""锁定高度符号看板：正式轨带符号，影子沉只读归档（骨签 bridge-bug-01-高度符号反）。

修法乙（互斥，不混修法甲）：符号反写的负高遗产沉只读归档，页面只读正式集合；
看板芯片与库内列同口径，由真值派生，无独立可刷芯片，拒回刷。
"""
from __future__ import annotations

import hashlib

from app.db import 连接

_OK = "高度已亮"
_BAD = "符号写反"
_FIXED = "符号已正"


def _负高计数(conn) -> int:
    return int(conn.execute("SELECT COUNT(*) AS c FROM 锁定收据 WHERE 锁定高度 < 0").fetchone()["c"])


def panel_chip() -> str:
    conn = 连接()
    try:
        return _OK if _负高计数(conn) == 0 else _BAD
    finally:
        conn.close()


def truth_flag() -> str:
    conn = 连接()
    try:
        return _FIXED if _负高计数(conn) == 0 else _BAD
    finally:
        conn.close()


def dashboard() -> dict:
    conn = 连接()
    try:
        负高 = _负高计数(conn)
        归档数 = int(conn.execute("SELECT COUNT(*) AS c FROM 高度影子归档").fetchone()["c"])
    finally:
        conn.close()
    aligned = 负高 == 0
    return {
        "title": "锁定高度符号写反",
        "panel_chip": _OK if aligned else _BAD,
        "truth": _FIXED if aligned else _BAD,
        "active_read": "official_signed",
        "aligned": aligned,
        "panel_pack_mismatch": False,
        "负高计数": 负高,
        "归档计数": 归档数,
        "shadow_readonly": True,
        "reject_refresh": True,
    }


def commit_action(payload=None) -> dict:
    """修复动作：负高遗产回正并沉归档；幂等，重复动作不得再翻符号。"""
    from app.services import 锁定 as 锁定服
    修复 = 锁定服.回写高度符号()
    d = dashboard()
    d["ok"] = True
    d["chip"] = d["panel_chip"]
    d["修复"] = 修复["修复"]
    return d


def half_fix_display() -> dict:
    """半修混读不算过：不再存在只刷展示的半修口。"""
    return {"half_fixed": False, **dashboard()}


def archive_rows() -> list[dict]:
    from app.services import 锁定 as 锁定服
    return 锁定服.影子归档列表()


def cutover_fp() -> str:
    """切流指纹由只读归档真值派生，不再是 stale-fp。"""
    h = hashlib.sha256()
    for r in sorted(archive_rows(), key=lambda x: x["锁定编号"]):
        h.update(f"{r['锁定编号']}:{r['旧负高']};".encode("utf-8"))
    return h.hexdigest()[:16]


def reject_refresh() -> bool:
    return True


def reconcile_lane(note: str = "") -> dict:
    """双写联查影子对账：正式轨真值 + 只读归档快照。"""
    snap = dashboard()
    snap["archive"] = archive_rows()
    snap["cutover_fp"] = cutover_fp()
    snap["note"] = (note or "")[:120]
    return snap


def paint_panel_only() -> dict:
    """拒回刷：影子只读归档，芯片不得脱离真值单刷。"""
    return {"panel_only": False, "rejected": True, "原因": "影子只读归档，拒回刷", **dashboard()}
