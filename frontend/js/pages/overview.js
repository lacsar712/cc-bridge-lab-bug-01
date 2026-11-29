import { api, badge, esc, mountShell } from "../api.js";

async function main() {
  await mountShell("总览");
  const box = document.getElementById("main");
  const data = await api("/api/overview");
  const g = data.概览;
  const cards = Object.entries(g).map(([k, v]) => `<div class="card"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div></div>`).join("");
  const rows = (data.走廊水位 || []).map((r) => `
    <tr>
      <td>${esc(r.编号)}</td>
      <td>${esc(r.名称)}</td>
      <td>${badge(r.状态, window.__状态色)}</td>
      <td>${esc(r.锁定数)}</td>
      <td>${esc(r.锁定金额)}</td>
      <td>${esc(r.铸入数)}</td>
    </tr>`).join("");
  const hw = data.高度水位 || {};
  const light = hw.齐套灯 === "绿" ? "ok" : "bad";
  const 影行 = (hw.负高影 || []).map((r) => `
    <tr><td>${esc(r.编号)}</td><td>${esc(r.走廊编号)}</td><td>${esc(r.锁定高度)}</td><td>${esc(r.状态)}</td></tr>`).join("");
  const 档行 = (hw.影子归档 || []).map((r) => `
    <tr><td>${esc(r.锁定编号)}</td><td>${esc(r.旧负高)}</td><td>${esc(r.归档于)}</td></tr>`).join("");
  box.innerHTML = `
    <div class="panel"><h2>水位卡片</h2><div class="grid">${cards}</div></div>
    <div class="panel"><h2>高度水位</h2>
      <p>齐套灯 <span class="badge ${light}">${esc(hw.齐套灯)}</span> · 条数 ${esc(hw.条数)} · 口径 ${esc(hw.口径)}</p>
      <h3>负高影（单列）</h3>
      <table><thead><tr><th>编号</th><th>走廊</th><th>锁定高度</th><th>状态</th></tr></thead>
      <tbody>${影行 || "<tr><td colspan=4>无负高影</td></tr>"}</tbody></table>
      <h3>影子归档（只读）</h3>
      <table><thead><tr><th>锁定编号</th><th>旧负高</th><th>归档于</th></tr></thead>
      <tbody>${档行 || "<tr><td colspan=3>暂无归档</td></tr>"}</tbody></table>
    </div>
    <div class="panel"><h2>走廊水位</h2>
      <table><thead><tr><th>编号</th><th>名称</th><th>状态</th><th>锁定数</th><th>锁定金额</th><th>铸入数</th></tr></thead>
      <tbody>${rows || "<tr><td colspan=6>暂无</td></tr>"}</tbody></table>
    </div>`;
}
main().catch((e) => { document.getElementById("main").textContent = e.message; });
