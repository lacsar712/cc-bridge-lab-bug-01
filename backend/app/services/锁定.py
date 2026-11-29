"""源链锁定收据装载与查询。"""
from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path

from app.db import 夹具目录, 连接
from app.services import 走廊 as 走廊服
from app.services import 桥规 as 规
from app.services import 校验 as 校
from app.services.时间 import 此刻


def _附口径(row: dict) -> dict:
    """锁定详情要看得出高度口径与精度是否被截。"""
    h = row.get("锁定高度")
    try:
        完整 = float(h).is_integer()
    except (TypeError, ValueError):
        完整 = False
    row["高度口径"] = "带符号正式轨"
    row["高度精度"] = "完整" if 完整 else "被截"
    return row


def _检查高度(值) -> int:
    """锁定高度须为正整数；小数或带分数字符串按精度被截拒载，不得 int() 静默截断。"""
    if isinstance(值, bool):
        raise ValueError("锁定高度须为正整数")
    if isinstance(值, int):
        h = 值
    elif isinstance(值, float):
        if not 值.is_integer():
            raise ValueError("锁定高度精度被截：须为整数")
        h = int(值)
    else:
        s = str(值 or "").strip()
        try:
            h = int(s)
        except (TypeError, ValueError):
            raise ValueError("锁定高度精度被截：须为整数") from None
    if h < 1:
        raise ValueError("锁定高度须为正整数")
    return h


def 列表(走廊编号: str | None = None, 状态: str | None = None) -> list[dict]:
    conn = 连接()
    try:
        sql = "SELECT * FROM 锁定收据 WHERE 1=1"
        args: list = []
        if 走廊编号:
            sql += " AND 走廊编号=?"
            args.append(走廊编号)
        if 状态:
            sql += " AND 状态=?"
            args.append(状态)
        sql += " ORDER BY 装载于 DESC, 编号 DESC"
        return [_附口径(dict(r)) for r in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()


def 取(编号: str) -> dict:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 锁定收据 WHERE 编号=?", (编号,)).fetchone()
        if not row:
            raise ValueError(f"锁定收据不存在：{编号}")
        return _附口径(dict(row))
    finally:
        conn.close()


def 回写高度符号() -> dict:
    """修口钉死后回写高度：负高遗产 ABS 回正（幂等，不得互盖翻符号），旧负高沉只读影子归档。"""
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 编号, 锁定高度 FROM 锁定收据 WHERE 锁定高度 < 0 ORDER BY 编号"
        ).fetchall()
        ts = 此刻()
        for r in rows:
            conn.execute(
                "INSERT OR IGNORE INTO 高度影子归档(锁定编号, 旧负高, 归档于) VALUES (?,?,?)",
                (r["编号"], r["锁定高度"], ts),
            )
        conn.execute("UPDATE 锁定收据 SET 锁定高度 = ABS(锁定高度) WHERE 锁定高度 < 0")
        conn.commit()
        return {"修复": len(rows), "归档": [dict(r) for r in rows]}
    finally:
        conn.close()


def 影子归档列表() -> list[dict]:
    """高度影单列：只读归档，影子不得冒充正式。"""
    conn = 连接()
    try:
        return [
            dict(r)
            for r in conn.execute(
                "SELECT 锁定编号, 旧负高, 归档于 FROM 高度影子归档 ORDER BY 归档于 DESC, 锁定编号"
            ).fetchall()
        ]
    finally:
        conn.close()


def _新编号() -> str:
    return "LK-" + uuid.uuid4().hex[:8].upper()


def _新批号() -> str:
    return "BAT-" + uuid.uuid4().hex[:6].upper()


def 手工装载(payload: dict) -> dict:
    走廊编号 = str(payload.get("走廊编号", "")).strip()
    走廊 = 走廊服.取(走廊编号)
    if 走廊["状态"] != "启用":
        raise ValueError("停用走廊不能装载锁定")
    哈希 = 校.检查哈希(str(payload.get("源交易哈希", "")), "源交易哈希")
    金额 = 校.检查金额(payload.get("金额"))
    资产 = str(payload.get("资产符号") or 走廊["资产符号"]).strip()
    if 资产 != 走廊["资产符号"]:
        raise ValueError("资产符号必须与走廊一致")
    高度 = _检查高度(payload.get("锁定高度", 0))
    备注 = str(payload.get("备注", "")).strip()
    批次号 = str(payload.get("批次号") or _新批号()).strip()
    conn = 连接()
    try:
        if 规.是否开启("同哈希幂等", True):
            hit = conn.execute("SELECT 编号 FROM 锁定收据 WHERE 源交易哈希=?", (哈希,)).fetchone()
            if hit:
                raise ValueError(f"源交易哈希已装载：{hit['编号']}")
        编号 = _新编号()
        ts = 此刻()
        try:
            conn.execute(
                "INSERT INTO 锁定收据(编号, 走廊编号, 批次号, 源交易哈希, 金额, 资产符号, 锁定高度, 状态, 装载于, 备注) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (编号, 走廊编号, 批次号, 哈希, 金额, 资产, 高度, "待证", ts, 备注),
            )
            conn.execute(
                "INSERT INTO 装载批(编号, 走廊编号, 夹具名, 条数, 状态, 装载于) VALUES (?,?,?,?,?,?)",
                (批次号 if 批次号.startswith("BAT-") else _新批号(), 走廊编号, "手工", 1, "完成", ts),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            # 双写互盖兜底：唯一索引拦住并发重复哈希
            conn.rollback()
            hit = conn.execute("SELECT 编号 FROM 锁定收据 WHERE 源交易哈希=?", (哈希,)).fetchone()
            raise ValueError(f"源交易哈希已装载：{hit['编号'] if hit else 哈希}") from None
    finally:
        conn.close()
    return 取(编号)


def 从夹具装载(走廊编号: str, 夹具名: str) -> dict:
    走廊 = 走廊服.取(走廊编号)
    if 走廊["状态"] != "启用":
        raise ValueError("停用走廊不能装载")
    path = Path(夹具目录) / 夹具名
    if not path.is_file():
        raise ValueError(f"夹具不存在：{夹具名}")
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data.get("锁定列表") or data.get("items") or []
    if not isinstance(items, list) or not items:
        raise ValueError("夹具里没有锁定列表")
    批次号 = _新批号()
    成功 = 0
    跳过 = []
    新建 = []
    conn = 连接()
    try:
        for it in items:
            哈希 = 校.检查哈希(str(it.get("源交易哈希", "")), "源交易哈希")
            if 规.是否开启("同哈希幂等", True):
                hit = conn.execute("SELECT 编号 FROM 锁定收据 WHERE 源交易哈希=?", (哈希,)).fetchone()
                if hit:
                    跳过.append({"源交易哈希": 哈希, "原因": "已存在", "已有编号": hit["编号"]})
                    continue
            金额 = 校.检查金额(it.get("金额"))
            资产 = str(it.get("资产符号") or 走廊["资产符号"]).strip()
            if 资产 != 走廊["资产符号"]:
                跳过.append({"源交易哈希": 哈希, "原因": "资产不符"})
                continue
            try:
                高度 = _检查高度(it.get("锁定高度", 0))
            except ValueError as exc:
                # 夹具层：精度被截/非正高度须可见拒载，不得静默 int() 截断
                跳过.append({"源交易哈希": 哈希, "原因": str(exc)})
                continue
            编号 = _新编号()
            try:
                conn.execute(
                    "INSERT INTO 锁定收据(编号, 走廊编号, 批次号, 源交易哈希, 金额, 资产符号, 锁定高度, 状态, 装载于, 备注) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (编号, 走廊编号, 批次号, 哈希, 金额, 资产, 高度, "待证", 此刻(), str(it.get("备注", "")).strip()),
                )
            except sqlite3.IntegrityError:
                跳过.append({"源交易哈希": 哈希, "原因": "已存在"})
                continue
            新建.append(编号)
            成功 += 1
        conn.execute(
            "INSERT INTO 装载批(编号, 走廊编号, 夹具名, 条数, 状态, 装载于) VALUES (?,?,?,?,?,?)",
            (批次号, 走廊编号, 夹具名, 成功, "完成" if 成功 else "空批", 此刻()),
        )
        conn.commit()
    finally:
        conn.close()
    return {"批次号": 批次号, "成功": 成功, "新建": 新建, "跳过": 跳过}


def 装载批列表() -> list[dict]:
    conn = 连接()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM 装载批 ORDER BY 装载于 DESC").fetchall()]
    finally:
        conn.close()


def 改备注(编号: str, 备注: str) -> dict:
    取(编号)
    conn = 连接()
    try:
        conn.execute("UPDATE 锁定收据 SET 备注=? WHERE 编号=?", (备注.strip(), 编号))
        conn.commit()
    finally:
        conn.close()
    return 取(编号)
