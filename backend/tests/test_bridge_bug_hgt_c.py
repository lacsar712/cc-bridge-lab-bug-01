"""争用失败测：双写高度互盖符号反写 —— 并发写口层（骨签 bridge-bug-01-高度符号反）。

并发双请求压同一把锁：同哈希幂等须一胜一负，只落一条且高度为正；
并发双路回写同一负高遗产：ABS 幂等不得互盖翻回负值，影子归档只读一条。
"""
import asyncio
import threading

import pytest


async def _login(client):
    res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
    assert res.status == 200


@pytest.mark.asyncio
async def test_并发双请求压同一把锁(app_client):
    client = await app_client()
    try:
        await _login(client)
        body = {
            "走廊编号": "CR-ETH-BSC",
            "源交易哈希": "0xhgtcc111111111111111111111111111111111",
            "金额": 8.0,
            "锁定高度": 200777,
        }
        r1, r2 = await asyncio.gather(
            client.post("/api/locks/manual", json=body),
            client.post("/api/locks/manual", json=dict(body)),
        )
        codes = sorted([r1.status, r2.status])
        assert codes == [200, 400], "同哈希双写须一胜一负，不得双双落库"
        rows = (await (await client.get("/api/locks")).json())["列表"]
        hits = [x for x in rows if x["源交易哈希"] == body["源交易哈希"]]
        assert len(hits) == 1, "双写不得互盖落两条"
        assert hits[0]["锁定高度"] == 200777, "胜方高度须为正，不得符号反写"
    finally:
        await client.close()


def test_并发回写不得互盖翻符号(tmp_path):
    import app.db as db
    data = tmp_path / "data"
    db.数据目录 = data
    db.库路径 = data / "桥索.db"
    from app.seed import 确保种子
    确保种子()
    from app.db import 连接
    conn = 连接()
    conn.execute(
        "INSERT INTO 锁定收据(编号, 走廊编号, 批次号, 源交易哈希, 金额, 资产符号, 锁定高度, 状态, 装载于, 备注) VALUES (?,?,?,?,?,?,?,?,?,?)",
        ("LK-NEGC1", "CR-ETH-BSC", "BAT-N3", "0xhgtnegc11111111111111111111111111111111",
         3.0, "USDC", -188003, "待证", "2026-01-01 00:00:00", "并发回写靶"),
    )
    conn.commit()
    conn.close()
    from app.services import 锁定 as 锁定服
    out = []
    ts = [threading.Thread(target=lambda: out.append(锁定服.回写高度符号())) for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert any(o["修复"] >= 1 for o in out), "至少一路须见到负高遗产"
    assert 锁定服.取("LK-NEGC1")["锁定高度"] == 188003, "并发回写不得互盖翻回负值"
    arch = [a for a in 锁定服.影子归档列表() if a["锁定编号"] == "LK-NEGC1"]
    assert len(arch) == 1, "影子归档只读一条，双写不得互盖"
    assert arch[0]["旧负高"] == -188003
