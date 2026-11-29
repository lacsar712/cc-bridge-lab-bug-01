"""失败测乙：校验把负高影误标正高绿 —— 读高粉饰与水位灯层（骨签 bridge-bug-01-高度符号反）。

读高必须带符号：负高影如实列出、单列展示，水位灯遇负高影须红；
看板芯片与库内列同口径，影子不得冒充正式。
"""
import pytest


def test_高度粉饰不得把负高影标正高绿():
    from app.services import 校验 as 校
    out = 校.高度粉饰(-188001)
    assert out["高度"] == -188001, "读高不得取绝对值粉饰"
    assert out["展示"] != "正高绿", "负高影不得误标正高绿"
    assert out["truth"] == -188001


@pytest.mark.asyncio
async def test_水位灯遇负高影须红且影单列(app_client):
    client = await app_client()
    try:
        res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
        assert res.status == 200
        # 直插一条负高遗产（符号反写的影子行）
        from app.db import 连接
        conn = 连接()
        conn.execute(
            "INSERT INTO 锁定收据(编号, 走廊编号, 批次号, 源交易哈希, 金额, 资产符号, 锁定高度, 状态, 装载于, 备注) VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("LK-NEGB1", "CR-ETH-BSC", "BAT-N2", "0xhgtnegb11111111111111111111111111111111",
             2.0, "USDC", -188002, "待证", "2026-01-01 00:00:00", "负高影"),
        )
        conn.commit()
        conn.close()
        from app.services import 统计 as 统计服
        水 = 统计服.高度水位()
        assert 水["齐套灯"] == "红", "负高影存在时水位灯不得亮绿"
        影 = 水["负高影"]
        assert any(r["编号"] == "LK-NEGB1" and r["锁定高度"] == -188002 for r in 影), "高度影须单列"
        # 正式轨读回带符号真值，影子不得冒充正式
        rows = (await (await client.get("/api/locks")).json())["列表"]
        hit = [x for x in rows if x["编号"] == "LK-NEGB1"][0]
        assert hit["锁定高度"] == -188002
        # 看板不得假绿：芯片与真相同口径
        board = await (await client.get("/api/hgtflip/看板")).json()
        assert board["aligned"] is False
        assert board["panel_pack_mismatch"] is False
        # 修复动作：负高沉只读归档，水位转绿，影子仍单列可查
        r = await client.post("/api/hgtflip/动作", json={})
        done = await r.json()
        assert done["aligned"] is True
        assert done["truth"] == "符号已正"
        水2 = 统计服.高度水位()
        assert 水2["齐套灯"] == "绿"
        assert 水2["负高影"] == []
        from app.services import 锁定 as 锁定服
        arch = [a for a in 锁定服.影子归档列表() if a["锁定编号"] == "LK-NEGB1"]
        assert len(arch) == 1 and arch[0]["旧负高"] == -188002
        assert 锁定服.取("LK-NEGB1")["锁定高度"] == 188002
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_贯验卡看得出差额精度是否被截(app_client):
    client = await app_client()
    try:
        res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
        assert res.status == 200
        prev = await (await client.get("/api/reconcile/preview?走廊编号=CR-ETH-BSC")).json()
        assert "差额精度" in prev, "贯验卡须看得出精度是否被截"
        assert prev["差额精度"] in ("完整", "被截")
    finally:
        await client.close()
