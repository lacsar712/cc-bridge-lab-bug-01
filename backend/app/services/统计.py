"""总览统计。"""
from __future__ import annotations

from app.db import 连接


def 概览() -> dict:
    conn = 连接()
    try:
        def c(sql: str) -> int:
            return int(conn.execute(sql).fetchone()[0])

        return {
            "走廊启用": c("SELECT COUNT(*) FROM 走廊 WHERE 状态='启用'"),
            "走廊停用": c("SELECT COUNT(*) FROM 走廊 WHERE 状态='停用'"),
            "锁定待证": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='待证'"),
            "锁定已证": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='已证'"),
            "锁定已铸": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='已铸'"),
            "锁定回退": c("SELECT COUNT(*) FROM 锁定收据 WHERE 状态='超时回退'"),
            "证明通过": c("SELECT COUNT(*) FROM 证明单 WHERE 状态='通过'"),
            "铸入条数": c("SELECT COUNT(*) FROM 铸入账 WHERE 状态='已铸入'"),
            "回退待办": c("SELECT COUNT(*) FROM 回退匣 WHERE 状态='待回退'"),
            "贯验落差": c("SELECT COUNT(*) FROM 贯验报告 WHERE 结论='落差'"),
        }
    finally:
        conn.close()


def 走廊水位() -> list[dict]:
    conn = 连接()
    try:
        rows = conn.execute(
            """
            SELECT c.编号, c.名称, c.状态,
              (SELECT COUNT(*) FROM 锁定收据 l WHERE l.走廊编号=c.编号) AS 锁定数,
              (SELECT COALESCE(SUM(金额),0) FROM 锁定收据 l WHERE l.走廊编号=c.编号) AS 锁定金额,
              (SELECT COUNT(*) FROM 铸入账 m JOIN 锁定收据 l ON l.编号=m.锁定编号 WHERE l.走廊编号=c.编号 AND m.状态='已铸入') AS 铸入数
            FROM 走廊 c
            ORDER BY c.编号
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()



def 高度水位() -> dict:
    """水位灯从库内带符号真值派生：负高影单列，灯遇影转红，不得恒绿（骨签 bridge-bug-01-高度符号反）。"""
    conn = 连接()
    try:
        条数 = int(conn.execute("SELECT COUNT(*) AS c FROM 锁定收据").fetchone()["c"])
        负高影 = [
            dict(r)
            for r in conn.execute(
                "SELECT 编号, 走廊编号, 锁定高度, 状态 FROM 锁定收据 WHERE 锁定高度 < 0 ORDER BY 编号"
            ).fetchall()
        ]
        影子归档 = [
            dict(r)
            for r in conn.execute(
                "SELECT 锁定编号, 旧负高, 归档于 FROM 高度影子归档 ORDER BY 归档于 DESC, 锁定编号"
            ).fetchall()
        ]
    finally:
        conn.close()
    return {
        "条数": 条数,
        "负高影": 负高影,
        "影子归档": 影子归档,
        "齐套灯": "绿" if not 负高影 else "红",
        "口径": "带符号正式轨",
    }
