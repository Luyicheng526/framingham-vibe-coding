"""第 1 題：用原始資料產生互動式描述性統計報告。

用法：python src/q1_report.py
輸出：docs/q1_descriptive_v1.html（已存在時自動存成 v2、v3…，不覆蓋舊版）
     results/q1_summary.json（報告裡的數字，重跑會完全相同）
"""
import json
import sys
from datetime import datetime

import numpy as np
import pandas as pd

from charts import 專案, 圖例, 橫條圖, 直條圖, 程式連結, 網頁, 表格, 跳脫
from download_data import 原始檔, 檢查原始檔
from rules import 套用規則, 檢查編碼, 欄位說明, 結果欄, 連續欄, 類別欄

標籤 = "q1-v1"
分箱 = {
    "age": range(30, 80, 5), "cigsPerDay": [0, 1, 10, 20, 30, 40, 80], "totChol": [100, 160, 200, 240, 280, 320, 500, 700],
    "sysBP": [80, 100, 120, 140, 160, 180, 200, 300], "diaBP": [40, 60, 70, 80, 90, 100, 110, 150],
    "BMI": [15, 18.5, 25, 30, 35, 40, 60], "heartRate": [40, 50, 60, 70, 80, 90, 100, 150],
    "glucose": [40, 60, 70, 80, 90, 100, 126, 200, 400],
}
類別名 = {"male": {0: "女", 1: "男"}, "education": {1: "1 高中肄業", 2: "2 高中畢業", 3: "3 專科/部分大學", 4: "4 大學"}}


def 計算摘要(d):
    """各欄摘要統計：全體，以及依 TenYearCHD 分組的平均。"""
    列 = []
    for 欄 in d.columns:
        s = d[欄]
        列.append({"欄位": 欄, "說明": 欄位說明[欄], "有效筆數": int(s.count()), "遺漏": int(s.isna().sum()),
                  "遺漏%": round(s.isna().mean() * 100, 2), "平均": round(s.mean(), 3), "標準差": round(s.std(), 3),
                  "最小": float(s.min()), "Q1": float(s.quantile(.25)), "中位數": float(s.median()),
                  "Q3": float(s.quantile(.75)), "最大": float(s.max()),
                  "CHD=0 平均": round(s[d[結果欄] == 0].mean(), 3), "CHD=1 平均": round(s[d[結果欄] == 1].mean(), 3)})
    return 列


def 分組計數(d, 欄):
    """把一個欄位分段，算出 CHD=0 與 CHD=1 各有幾人。"""
    s, y = d[欄], d[結果欄]
    if 欄 in 類別欄:
        名稱 = 類別名.get(欄, {0: "否", 1: "是"})
        遮罩 = [(名, s == 值) for 值, 名 in 名稱.items()]
    else:
        界 = list(分箱[欄])
        # 每段包含左端、不包含右端
        遮罩 = [(("0" if (a, b) == (0, 1) else f"{a:g}–<{b:g}"), (s >= a) & (s < b)) for a, b in zip(界, 界[1:])]
        assert sum(m.sum() for _, m in 遮罩) == s.count(), f"{欄} 有數值落在分段之外"
    return [{"分段": 名, "CHD=0": int((m & (y == 0)).sum()), "CHD=1": int((m & (y == 1)).sum())} for 名, m in 遮罩]


def 圖_分組分布(計數, 欄):
    """依 TenYearCHD 分組的圖，三種看法：組內百分比、人數、發生率。"""
    類 = [r["分段"] for r in 計數]
    n0, n1 = [r["CHD=0"] for r in 計數], [r["CHD=1"] for r in 計數]
    t0, t1 = sum(n0), sum(n1)
    p0, p1 = [n / t0 * 100 for n in n0], [n / t1 * 100 for n in n1]
    提 = [[f"{c}\n沒有冠心病：{n:,} 人（該組的 {p:.1f}%）" for c, n, p in zip(類, n0, p0)],
         [f"{c}\n有冠心病：{n:,} 人（該組的 {p:.1f}%）" for c, n, p in zip(類, n1, p1)]]
    兩組 = lambda a, b: [("沒有冠心病", a, 1), ("有冠心病", b, 2)]
    率 = [b / (a + b) * 100 if a + b >= 20 else None for a, b in zip(n0, n1)]
    率提 = [[f"{c}\n" + (f"發生率 {r:.1f}%（{b:,} / {a + b:,} 人）" if r is not None else f"只有 {a + b} 人，不到 20 人不畫")
           for c, r, a, b in zip(類, 率, n0, n1)]]
    名 = 欄位說明[欄]
    return {
        "pct": 圖例([("沒有冠心病", 1), ("有冠心病", 2)]) + 直條圖(類, 兩組(p0, p1), 軸名="占該組的百分比（%）", 橫軸名=名, 提示=提),
        "n": 圖例([("沒有冠心病", 1), ("有冠心病", 2)]) + 直條圖(類, 兩組(n0, n1), "{:,}", 軸名="人數", 橫軸名=名, 提示=提),
        "rate": 直條圖(類, [("發生率", 率, 2)], "{:.1f}%", 軸名="10 年冠心病發生率（%）", 橫軸名=名, 提示=率提, 標值=True),
    }


def 圖_遺漏(摘要):
    """各欄遺漏筆數，由多到少。"""
    列 = sorted((r for r in 摘要 if r["遺漏"]), key=lambda r: -r["遺漏"])
    return 橫條圖([(r["欄位"], r["遺漏"], f'{r["說明"]}\n遺漏 {r["遺漏"]:,} 筆（{r["遺漏%"]}%）') for r in 列])


def 主程式():
    sys.stdout.reconfigure(encoding="utf-8")
    指紋 = 檢查原始檔()
    d = pd.read_csv(原始檔)
    原文 = pd.read_csv(原始檔, dtype=str, keep_default_na=False)
    摘要, 編碼, 命中 = 計算摘要(d), 檢查編碼(原文), 套用規則(d)
    分布 = {c: 分組計數(d, c) for c in d.columns if c != 結果欄}
    遺漏格, 完整列 = int(d.isna().sum().sum()), int(len(d.dropna()))
    有病 = int(d[結果欄].sum())
    血糖缺 = d.glucose.isna()
    數字 = {
        "原始檔SHA256": 指紋, "列數": len(d), "欄數": d.shape[1], "重複列": int(d.duplicated().sum()), "遺漏格數": 遺漏格,
        "完整列數": 完整列, "冠心病人數": 有病, "冠心病比例%": round(有病 / len(d) * 100, 2), "摘要": 摘要, "編碼檢查": 編碼,
        "規則命中": [{"代號": r["代號"], "類型": r["類型"], "說明": r["說明"], "筆數": len(r["列"])} for r in 命中],
        "分組計數": 分布,
        "其他": {
            "支數空白者中抽菸人數": int(d[d.cigsPerDay.isna()].currentSmoker.sum()),
            "支數等於9人數": int((d.cigsPerDay == 9).sum()), "支數等於8人數": int((d.cigsPerDay == 8).sum()),
            "支數等於43人數": int((d.cigsPerDay == 43).sum()),
            "血糖有值者發生率%": round(float(d[~血糖缺][結果欄].mean()) * 100, 2), "血糖缺值者發生率%": round(float(d[血糖缺][結果欄].mean()) * 100, 2),
            "無糖尿病者最高血糖": float(d[d.diabetes == 0].glucose.max()),
            "血糖300以上且無糖尿病": int(((d.glucose >= 300) & (d.diabetes == 0)).sum()),
        },
    }
    (專案 / "results" / "q1_summary.json").write_text(json.dumps(數字, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

    版 = 1
    while (輸出 := 專案 / "docs" / f"q1_descriptive_v{版}.html").exists():
        版 += 1
    時間 = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    其 = 數字["其他"]
    圖塊, 選項 = [], []
    for 欄, 計數 in 分布.items():
        選項.append(f'<option value="{欄}">{欄}：{跳脫(欄位說明[欄])}</option>')
        for 種, 圖 in 圖_分組分布(計數, 欄).items():
            圖塊.append(f'<div data-chart="{欄}-{種}" hidden>{圖}</div>')
    類型 = list(dict.fromkeys(r["類型"] for r in 命中))
    規則表 = 表格(["代號", "類型", "檢查內容", "筆數", "處理", "理由"],
              [[r["代號"], r["類型"], r["說明"], len(r["列"]), r["決定"], r["理由"]] for r in 命中], 類別="rules")
    頁 = f"""
<h1>Framingham 資料：描述性統計與資料檢視</h1>
<p class="meta">報告版本 v{版}｜產生時間 {時間}（台灣時間）｜資料：原始檔 data/framingham.csv，未經清理<br>
資料版本：SHA-256 {指紋[:16]}…｜產生程式：{程式連結(主程式, 標籤)}</p>
<div class="tiles">
<div class="tile"><span>資料大小</span><b>{len(d):,} × {d.shape[1]}</b><span>筆 × 欄</span></div>
<div class="tile"><span>10 年冠心病</span><b>{數字["冠心病比例%"]}%</b><span>{有病:,} 人</span></div>
<div class="tile"><span>遺漏的格子</span><b>{遺漏格:,}</b><span>分布在 7 個欄位</span></div>
<div class="tile"><span>完全沒缺的列</span><b>{完整列:,}</b><span>占 {完整列 / len(d) * 100:.1f}%</span></div></div>
<section class="card"><h2>1. 有沒有冠心病，各項數值差在哪？</h2>
<div class="ctl"><label>選擇欄位 <select id="var">{"".join(選項)}</select></label>
<span role="group" aria-label="顯示方式"><button data-kind="pct" aria-pressed="true">組內百分比</button>
<button data-kind="n" aria-pressed="false">人數</button> <button data-kind="rate" aria-pressed="false">發生率</button></span></div>
{"".join(圖塊)}
<p class="note">把滑鼠移到長條上可以看人數。兩組人數差很多，比較形狀時請用「組內百分比」。這裡只看關聯，不能推論因果。</p>
<p class="note">圖表程式：{程式連結(圖_分組分布, 標籤)}</p></section>
<section class="card"><h2>2. 哪些欄位有遺漏？</h2>{圖_遺漏(摘要)}
<p>血糖（glucose）缺最多。血糖缺值的人，冠心病發生率是 {其["血糖缺值者發生率%"]}%，有血糖值的人是 {其["血糖有值者發生率%"]}%。
每天支數缺值的 29 人全部都是抽菸者（{其["支數空白者中抽菸人數"]} 人），所以不能直接補 0。</p>
<p class="note">圖表程式：{程式連結(圖_遺漏, 標籤)}</p></section>
<section class="card"><h2>3. 哪些數值其實代表遺漏？</h2>
<p>逐格用文字檢查。這份檔案用文字「NA」表示遺漏，沒有空白格、負數或 888／999 這類代碼。值為 9 或 99 的格子落在正常範圍內，屬於真的數值。</p>
{表格(list(編碼[0]), [list(r.values()) for r in 編碼])}
<p class="note">另一個現象：每天剛好 9 支有 {其["支數等於9人數"]} 人，8 支只有 {其["支數等於8人數"]} 人；43 支有 {其["支數等於43人數"]} 人，
看起來像是把區間換算成單一數字。定義檔沒有說明，原因未驗證。</p></section>
<section class="card"><h2>4. 不合理的數值與互相矛盾的欄位</h2>
<div class="ctl"><label>只看類型 <select id="type"><option value="">全部</option>{"".join(f"<option>{t}</option>" for t in 類型)}</select></label></div>
{規則表}<p class="note">界線是我們事先訂的檢查標準，不是欄位定義檔提供的。</p></section>
<section class="card"><h2>5. 各欄摘要統計</h2><p class="note">點欄名可以排序。0/1 欄位的平均就是「是」的比例。</p>
{表格(list(摘要[0]), [list(r.values()) for r in 摘要], 可排序=True)}
<p class="note">計算程式：{程式連結(計算摘要, 標籤)}</p></section>"""
    腳本 = """
let kind='pct';const sel=document.getElementById('var');
function draw(){document.querySelectorAll('[data-chart]').forEach(c=>c.hidden=c.dataset.chart!==sel.value+'-'+kind)}
sel.value='age';sel.onchange=draw;document.querySelectorAll('[data-kind]').forEach(b=>b.onclick=()=>{kind=b.dataset.kind;
document.querySelectorAll('[data-kind]').forEach(x=>x.setAttribute('aria-pressed',x===b));draw()});draw();
document.getElementById('type').onchange=e=>document.querySelectorAll('.rules tbody tr').forEach(r=>r.hidden=e.target.value&&r.cells[1].textContent!==e.target.value);
"""
    輸出.write_text(網頁("Framingham 描述性統計報告", 頁, 腳本), encoding="utf-8", newline="\n")
    print(f"讀取 {len(d):,} 筆 × {d.shape[1]} 欄；遺漏 {遺漏格} 格；完整列 {完整列:,}；冠心病 {有病} 人（{數字['冠心病比例%']}%）")
    for r in 數字["規則命中"]:
        print(f"  {r['代號']} {r['類型']}｜{r['說明']}：{r['筆數']} 筆")
    print("其他：", 其)
    print("報告已存成", 輸出.relative_to(專案).as_posix())


if __name__ == "__main__":
    主程式()
