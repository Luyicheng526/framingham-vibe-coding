"""畫圖共用工具：用 Python 直接產生 SVG，網頁不需要連外部套件，離線也能開。"""
import html
import inspect
import math
from pathlib import Path

專案 = Path(__file__).resolve().parent.parent
倉庫 = "https://github.com/Luyicheng526/framingham-vibe-coding"


def 跳脫(文字):
    return html.escape(str(文字), quote=True)


def 程式連結(函式, 標籤):
    """找出函式在哪個檔案、第幾行到第幾行，做成 GitHub 連結（固定在某個 tag，行號不會跑掉）。"""
    行, 起 = inspect.getsourcelines(函式)
    檔 = Path(inspect.getsourcefile(函式)).resolve().relative_to(專案).as_posix()
    訖 = 起 + len(行) - 1
    return (f'<a href="{倉庫}/blob/{標籤}/{檔}#L{起}-L{訖}" target="_blank" rel="noopener">'
            f'{檔} 第 {起}–{訖} 行</a>')


def 刻度(最大, 段=4):
    """找出好讀的刻度間隔。"""
    if 最大 <= 0:
        return [0, 1]
    粗 = 最大 / 段
    次方 = 10 ** math.floor(math.log10(粗))
    間隔 = next(m * 次方 for m in (1, 2, 2.5, 5, 10) if m * 次方 >= 粗)
    return [round(i * 間隔, 10) for i in range(math.ceil(最大 / 間隔 - 1e-9) + 1)]


def 直條圖(類別, 系列, 格式="{:.1f}", 軸名="", 橫軸名="", 提示=None, 寬=760, 高=320, 標值=False):
    """系列 = [(名稱, 數值清單, 顏色編號)]；數值為 None 表示人數太少不畫。"""
    左, 右, 上, 下 = 62, 12, 28, 52
    全部 = [v for _, 值, _ in 系列 for v in 值 if v is not None]
    軸 = 刻度(max(全部, default=1))
    頂 = 軸[-1]
    y = lambda v: 上 + (高 - 上 - 下) * (1 - v / 頂)
    格寬 = (寬 - 左 - 右) / len(類別)
    條寬 = min(24, (格寬 * 0.8 - 2 * (len(系列) - 1)) / len(系列))
    s = [f'<svg viewBox="0 0 {寬} {高}" role="img" aria-label="{跳脫(軸名)}">',
         f'<text x="{左 - 50}" y="14" class="ax">{跳脫(軸名)}</text>']
    for t in 軸:
        s.append(f'<line x1="{左}" x2="{寬 - 右}" y1="{y(t):.1f}" y2="{y(t):.1f}" class="{"base" if t == 0 else "grid"}"/>'
                 f'<text x="{左 - 8}" y="{y(t) + 4:.1f}" text-anchor="end" class="ax">{t:,g}</text>')
    總寬 = 條寬 * len(系列) + 2 * (len(系列) - 1)
    for i, 名 in enumerate(類別):
        中 = 左 + 格寬 * (i + 0.5)
        s.append(f'<text x="{中:.1f}" y="{高 - 下 + 18}" text-anchor="middle" class="ax">{跳脫(名)}</text>')
        for j, (系名, 值, 色) in enumerate(系列):
            v = 值[i]
            字 = 提示[j][i] if 提示 else (f"{名}｜{系名}：" + ("人數太少，不畫" if v is None else 格式.format(v)))
            x = 中 - 總寬 / 2 + j * (條寬 + 2)
            if v is not None and v > 0:
                h = y(0) - y(v)
                r = min(4, h, 條寬 / 2)
                s.append(f'<path class="s{色}" d="M{x:.1f},{y(0):.1f}V{y(v) + r:.1f}q0,{-r:.1f} {r:.1f},{-r:.1f}'
                         f'H{x + 條寬 - r:.1f}q{r:.1f},0 {r:.1f},{r:.1f}V{y(0):.1f}Z"/>')
            if 標值 and v is not None:
                s.append(f'<text x="{x + 條寬 / 2:.1f}" y="{y(v) - 6:.1f}" text-anchor="middle" class="val">{格式.format(v)}</text>')
            # 透明的感應區比長條大，滑鼠比較容易對到
            s.append(f'<rect class="hit" tabindex="0" x="{中 - 總寬 / 2 + j * (條寬 + 2) - 1:.1f}" y="{上}" width="{條寬 + 2:.1f}" '
                     f'height="{高 - 上 - 下}" data-tip="{跳脫(字)}"/>')
    if 橫軸名:
        s.append(f'<text x="{(左 + 寬 - 右) / 2}" y="{高 - 8}" text-anchor="middle" class="ax">{跳脫(橫軸名)}</text>')
    return "".join(s) + "</svg>"


def 橫條圖(列, 格式="{:,}", 寬=760, 標籤寬=150, 色=1):
    """列 = [(標籤, 數值, 提示)]，由上往下畫。"""
    列高, 上 = 28, 6
    頂 = max((v for _, v, _ in 列), default=1) or 1
    高 = 上 * 2 + 列高 * len(列)
    s = [f'<svg viewBox="0 0 {寬} {高}" role="img">']
    for i, (名, v, 提) in enumerate(列):
        y = 上 + i * 列高
        w = (寬 - 標籤寬 - 90) * v / 頂
        s.append(f'<text x="{標籤寬 - 10}" y="{y + 18}" text-anchor="end" class="lab">{跳脫(名)}</text>')
        if v:
            r = min(4, w)
            s.append(f'<path class="s{色}" d="M{標籤寬},{y + 4}h{w - r:.1f}q{r:.1f},0 {r:.1f},{r:.1f}v{18 - 2 * r:.1f}'
                     f'q0,{r:.1f} {-r:.1f},{r:.1f}H{標籤寬}Z"/>')
        s.append(f'<text x="{標籤寬 + w + 8:.1f}" y="{y + 18}" class="val">{格式.format(v)}</text>'
                 f'<rect class="hit" tabindex="0" x="0" y="{y}" width="{寬}" height="{列高}" data-tip="{跳脫(提)}"/>')
    s.append(f'<line x1="{標籤寬}" x2="{標籤寬}" y1="{上}" y2="{高 - 上}" class="base"/>')
    return "".join(s) + "</svg>"


def 圖例(項目):
    return '<div class="legend">' + "".join(
        f'<span><i class="b{色}"></i>{跳脫(名)}</span>' for 名, 色 in 項目) + "</div>"


def 表格(標題, 列, 可排序=False, 類別=""):
    """列的每一格會先跳脫；要放連結時請傳入 ('html', 內容)。"""
    格 = lambda v: v[1] if isinstance(v, tuple) else 跳脫("" if v is None else v)
    類 = f'{類別} sortable' if 可排序 else 類別
    return (f'<div class="scroll"><table class="{類}"><thead><tr>'
            + "".join(f"<th>{跳脫(t)}</th>" for t in 標題) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{格(v)}</td>" for v in r) + "</tr>" for r in 列)
            + "</tbody></table></div>")


樣式 = """
:root{color-scheme:light;--page:#f9f9f9;--card:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--base:#c2c2c2;
--s1:#257de0;--s2:#f47230;--s3:#00b894;--s9:#b4b4b4;--line:rgba(11,11,11,.12);--link:#1b64be}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--page:#0b0b0b;--card:#191919;--ink:#efefef;--ink2:#9c9c9c;
--grid:#303030;--base:#474747;--s1:#338ced;--s2:#e76624;--s3:#00a888;--s9:#6b6b6b;--line:rgba(255,255,255,.14);--link:#84b9f3}}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);line-height:1.7;
font-family:system-ui,-apple-system,"Segoe UI","Microsoft JhengHei",sans-serif}
main{max-width:1000px;margin:0 auto;padding:28px 18px 60px}h1{font-size:1.7rem;line-height:1.35;margin:0 0 8px}
h2{font-size:1.25rem;margin:0 0 6px}h3{font-size:1.02rem;margin:18px 0 6px}p{margin:6px 0 12px}a{color:var(--link)}
.meta,.note{color:var(--ink2);font-size:.9rem}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;
padding:20px;margin:18px 0}svg{display:block;width:100%;height:auto;font-family:inherit}
.ax{font-size:12px;fill:var(--ink2)}.lab{font-size:13px;fill:var(--ink)}.val{font-size:12px;fill:var(--ink)}
.grid{stroke:var(--grid)}.base{stroke:var(--base)}.ref{stroke:var(--ink2);stroke-width:1.5;stroke-dasharray:6 4}
.s1{fill:var(--s1)}.s2{fill:var(--s2)}.s3{fill:var(--s3)}.s9{fill:var(--s9)}
.l1{stroke:var(--s1);fill:none;stroke-width:2}.ring{stroke:var(--card);stroke-width:2}
.hit{fill:transparent;outline:none}.hit:hover,.hit:focus{fill:var(--ink);fill-opacity:.07}
.legend{display:flex;gap:18px;flex-wrap:wrap;font-size:.9rem;margin:6px 0}.legend i{display:inline-block;width:12px;height:12px;
border-radius:3px;margin-right:6px;vertical-align:-1px}.b1{background:var(--s1)}.b2{background:var(--s2)}.b3{background:var(--s3)}.b9{background:var(--s9)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:14px 0}
.tile{border:1px solid var(--line);border-radius:8px;padding:12px;background:var(--card)}.tile b{display:block;font-size:1.5rem;line-height:1.3}
.tile span{color:var(--ink2);font-size:.88rem}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.88rem}
th,td{padding:7px 9px;border-bottom:1px solid var(--grid);text-align:left;vertical-align:top}th{white-space:nowrap;color:var(--ink2)}
td{font-variant-numeric:tabular-nums}.sortable th{cursor:pointer}.sortable th:after{content:" ↕";opacity:.5}
.ctl{display:flex;gap:14px;flex-wrap:wrap;align-items:center;margin:10px 0}select,button{font:inherit;color:var(--ink);
background:var(--card);border:1px solid var(--base);border-radius:7px;padding:6px 11px;cursor:pointer}
button[aria-selected=true],button[aria-pressed=true]{background:var(--ink);color:var(--card);border-color:var(--ink)}
.info{border-left:3px solid var(--base);padding:2px 0 2px 14px;margin:14px 0 4px;font-size:.93rem}.info p{margin:3px 0}
details{margin:10px 0}summary{cursor:pointer;color:var(--link)}code{font-size:.9em}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--card);padding:6px 10px;border-radius:6px;font-size:.85rem;
max-width:300px;opacity:0;z-index:9;white-space:pre-line}[hidden]{display:none!important}
"""

共用腳本 = """
const tip=document.getElementById('tip');
function showTip(e,el){tip.textContent=el.dataset.tip;tip.style.opacity=1;
 const b=el.getBoundingClientRect(),x=e.clientX??(b.left+b.width/2),y=e.clientY??b.top;
 tip.style.left=Math.max(4,Math.min(x+14,innerWidth-tip.offsetWidth-8))+'px';tip.style.top=Math.max(4,y-tip.offsetHeight-10)+'px'}
document.addEventListener('pointermove',e=>{const t=e.target.closest?.('[data-tip]');t?showTip(e,t):tip.style.opacity=0});
addEventListener('scroll',()=>tip.style.opacity=0,{passive:true});
document.addEventListener('focusin',e=>{const t=e.target.closest?.('[data-tip]');t?showTip({},t):tip.style.opacity=0});
document.querySelectorAll('table.sortable').forEach(t=>t.querySelectorAll('th').forEach((h,i)=>h.addEventListener('click',()=>{
 const b=t.tBodies[0],d=h.dataset.d==='1'?-1:1;h.dataset.d=d;const v=r=>r.cells[i].textContent.replace(/[,%]/g,'');
 [...b.rows].sort((p,q)=>{const a=v(p),c=v(q),n=a-c;return d*(isNaN(n)||a===''||c===''?a.localeCompare(c):n)}).forEach(r=>b.append(r))})));
"""


def 網頁(標題, 內容, 腳本=""):
    return (f'<!DOCTYPE html>\n<html lang="zh-Hant"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{跳脫(標題)}</title>'
            f'<style>{樣式}</style></head><body><main>{內容}</main><div id="tip" role="status"></div>'
            f'<script>{共用腳本}{腳本}</script></body></html>\n')
