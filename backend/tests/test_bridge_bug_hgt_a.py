"""失败测甲：正高度落库成负值 —— 落库符号层（骨签 bridge-bug-01-高度符号反）。

复现：夹具键正高度装载。正高度必须带符号落库，不得写成负值；
小数高度不得被 int() 静默截断；负高遗产回写一次到位且幂等。
"""
import json

import pytest


async def _login(client):
    res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
    assert res.status == 200


@pytest.mark.asyncio
async def test_手工装载正高度落库须为正(app_client):
    client = await app_client()
    try:
        await _login(client)
        r = await client.post("/api/locks/manual", json={
            "走廊编号": "CR-ETH-BSC",
            "源交易哈希": "0xhgtaa111111111111111111111111111111111",
            "金额": 3.5,
            "锁定高度": 200901,
        })
        assert r.status == 200, await r.text()
        lock = await r.json()
        assert lock["锁定高度"] == 200901, "正高度不得落库成负值"
        # 锁定详情要看得出高度口径与精度是否被截
        assert lock["高度口径"] == "带符号正式轨"
        assert lock["高度精度"] == "完整"
        # 列表读回与库内列同口径
        rows = (await (await client.get("/api/locks")).json())["列表"]
        hit = [x for x in rows if x["编号"] == lock["编号"]][0]
        assert hit["锁定高度"] == 200901
        assert hit["高度精度"] == "完整"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_夹具正高度装载落库为正(app_client):
    # 复现基线：夹具键正高度装载，三条正高度全部带符号落库
    client = await app_client()
    try:
        await _login(client)
        r = await client.post("/api/locks/fixture", json={
            "走廊编号": "CR-ETH-BSC", "夹具名": "锁定样例_正常.json",
        })
        assert r.status == 200, await r.text()
        data = await r.json()
        assert data["成功"] == 3
        rows = (await (await client.get("/api/locks")).json())["列表"]
        loaded = [x for x in rows if x["编号"] in data["新建"]]
        assert len(loaded) == 3
        for x in loaded:
            assert x["锁定高度"] > 0, "夹具正高度不得落负"
        assert sorted(x["锁定高度"] for x in loaded) == [200101, 200102, 200103]
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_夹具小数高度不得静默截断(app_client, tmp_path, monkeypatch):
    # 夹具层：小数高度须以“精度被截”拒载，不得 int() 静默截断
    client = await app_client()
    try:
        await _login(client)
        import app.services.锁定 as 锁定服
        fx = tmp_path / "fx"
        fx.mkdir()
        (fx / "小数高度.json").write_text(json.dumps({
            "锁定列表": [
                {"源交易哈希": "0xhgtdd222222222222222222222222222222222", "金额": 1.0, "锁定高度": 200101.7},
                {"源交易哈希": "0xhgtdd333333333333333333333333333333333", "金额": 1.0, "锁定高度": 200105},
            ]
        }), encoding="utf-8")
        monkeypatch.setattr(锁定服, "夹具目录", fx)
        out = 锁定服.从夹具装载("CR-ETH-BSC", "小数高度.json")
        assert out["成功"] == 1
        assert len(out["跳过"]) == 1
        assert "精度" in out["跳过"][0]["原因"], "小数高度须报精度被截，不得静默截断"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_负高遗产回写一次到位且影子沉归档(app_client):
    # 修口钉死后回写高度：负高遗产 ABS 回正且幂等，旧负高沉只读影子归档
    client = await app_client()
    try:
        await _login(client)
        from app.db import 连接
        conn = 连接()
        conn.execute(
            "INSERT INTO 锁定收据(编号, 走廊编号, 批次号, 源交易哈希, 金额, 资产符号, 锁定高度, 状态, 装载于, 备注) VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("LK-NEGA1", "CR-ETH-BSC", "BAT-N1", "0xhgtnega11111111111111111111111111111111",
             1.0, "USDC", -188001, "待证", "2026-01-01 00:00:00", "负高遗产"),
        )
        conn.commit()
        conn.close()
        from app.services import 锁定 as 锁定服
        first = 锁定服.回写高度符号()
        assert first["修复"] == 1
        assert 锁定服.取("LK-NEGA1")["锁定高度"] == 188001, "回写后正式轨须为正"
        # 影子沉只读归档，高度影单列
        arch = [a for a in 锁定服.影子归档列表() if a["锁定编号"] == "LK-NEGA1"]
        assert len(arch) == 1 and arch[0]["旧负高"] == -188001
        # 幂等：再回写不得翻回负值，归档不得互盖
        second = 锁定服.回写高度符号()
        assert second["修复"] == 0
        assert 锁定服.取("LK-NEGA1")["锁定高度"] == 188001
        arch2 = [a for a in 锁定服.影子归档列表() if a["锁定编号"] == "LK-NEGA1"]
        assert len(arch2) == 1
    finally:
        await client.close()
