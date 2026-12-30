"""第 4 題：把第 1–3 題的結果整理成一份互動網頁報告。

用法：python src/q4_report.py
輸出：docs/index.html（GitHub Pages 首頁）
所有數字都從 results/、autoresearch/ 的程式輸出讀進來，這裡不手動輸入分析數字。
"""
import json
import sys
from datetime import datetime

from charts import 專案, 倉庫, 刻度, 圖例, 橫條圖, 直條圖, 程式連結, 網頁, 表格, 跳脫
from q1_report import 分組計數, 圖_分組分布, 計算摘要
from q2_clean import 清理
from rules import 套用規則, 欄位說明

標籤 = "final-v1"  # 連結固定指向這個 tag，之後改程式行號也不會錯位


def 讀結果():
    """讀進前三題程式的輸出。"""
    讀 = lambda f: json.loads((專案 / "results" / f).read_text(encoding="utf-8"))
    紀錄夾 = sorted((專案 / "autoresearch").glob("loop-*"))[-1]
    行 = (紀錄夾 / "loop-results.tsv").read_text(encoding="utf-8").splitlines()[1:]
    頭 = 行[0].split("\t")
    輪 = [dict(zip(頭, r.split("\t"))) for r in 行[1:]]
    for r in 輪:
        r["metric"], r["iteration"] = float(r["metric"]), int(r["iteration"])
    return 讀("q1_summary.json"), 讀("q2_summary.json"), 輪, 讀("final_test.json"), 紀錄夾


def 圖_原始遺漏(q1):
    """章節一：原始資料各欄遺漏筆數。"""
    列 = sorted((r for r in q1["摘要"] if r["遺漏"]), key=lambda r: -r["遺漏"])
    return 橫條圖([(r["欄位"], r["遺漏"], f'{r["說明"]}\n遺漏 {r["遺漏"]:,} 筆（{r["遺漏%"]}%）') for r in 列])


def 表_可疑值(q2):
    """章節一：可疑值檢查結果，只列有命中的規則。"""
    return 表格(["檢查內容", "類型", "筆數", "決定"],
              [[r["說明"], r["類型"], r["筆數"], r["決定"]] for r in q2["可疑值規則"] if r["筆數"]])


def 圖_清理前後(q2):
    """章節二：各欄遺漏筆數，清理前後並排。"""
    欄 = [c for c, v in q2["各欄遺漏"].items() if v["清理後"]]
    前, 後 = ([q2["各欄遺漏"][c][k] for c in 欄] for k in ("清理前", "清理後"))
    return (圖例([("清理前", 9), ("清理後", 1)])
            + 直條圖(欄, [("清理前", 前, 9), ("清理後", 後, 1)], "{:,}", 軸名="遺漏筆數", 標值=True))


def 表_清理前後(q2):
    """章節二：清理前後的整體數字。"""
    a, b, c = q2["完整列數"], q2["遺漏格數"], q2["totChol"]
    return 表格(["項目", "清理前", "清理後"], [
        ["總列數", f'{q2["列數"]:,}', f'{q2["列數"]:,}'], ["完整列數", f'{a["清理前"]:,}', f'{a["清理後"]:,}'],
        ["遺漏格數", b["清理前"], b["清理後"]],
        ["總膽固醇最大值（mg/dL）", f'{c["清理前"]["最大"]:g}', f'{c["清理後"]["最大"]:g}'],
        ["總膽固醇平均（mg/dL）", f'{c["清理前"]["平均"]:.1f}', f'{c["清理後"]["平均"]:.1f}']])


def 圖_各輪(輪):
    """章節三：每一輪的 CV AUC；實心是保留，空心是放棄，線是目前最佳。"""
    寬, 高, 左, 右, 上, 下 = 760, 330, 62, 20, 28, 50
    低, 頂 = 0.720, 0.740
    x = lambda i: 左 + (寬 - 左 - 右) * (i + 0.5) / len(輪)
    y = lambda v: 上 + (高 - 上 - 下) * (頂 - v) / (頂 - 低)
    assert all(低 <= r["metric"] <= 頂 for r in 輪), "有分數超出座標範圍"
    s = [f'<svg viewBox="0 0 {寬} {高}" role="img"><text x="12" y="14" class="ax">5-fold CV 平均 AUC（縱軸從 {低:.2f} 開始）</text>']
    for k in range(5):
        v = 低 + (頂 - 低) * k / 4
        s.append(f'<line x1="{左}" x2="{寬 - 右}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/>'
                 f'<text x="{左 - 8}" y="{y(v) + 4:.1f}" text-anchor="end" class="ax">{v:.3f}</text>')
    最佳, 路 = 0, ""
    for r in 輪:
        新 = max(最佳, r["metric"]) if r["status"] in ("baseline", "keep") else 最佳
        路 += f'M{x(r["iteration"]):.1f},{y(新):.1f}' if not 路 else f'H{x(r["iteration"]):.1f}V{y(新):.1f}'
        最佳 = 新
    s.append(f'<path d="{路}" class="l1"/>')
    for r in 輪:
        i, v, 留 = r["iteration"], r["metric"], r["status"] in ("baseline", "keep")
        樣 = 'class="s1 ring"' if 留 else 'style="fill:var(--card);stroke:var(--ink2);stroke-width:2"'
        s.append(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="6" {樣}/>')
        if r["status"] == "baseline" or v == 最佳:
            s.append(f'<text x="{x(i):.1f}" y="{y(v) - 12:.1f}" text-anchor="middle" class="val">{v:.4f}</text>')
        s.append(f'<text x="{x(i):.1f}" y="{高 - 26}" text-anchor="middle" class="ax">{"基準" if i == 0 else i}</text>'
                 f'<rect class="hit" tabindex="0" x="{x(i) - 24:.1f}" y="{上}" width="48" height="{高 - 上 - 下}" '
                 f'data-tip="{跳脫(名稱(r))}\n{跳脫(r["description"])}\nCV AUC {v:.4f}（{中文狀態[r["status"]]}）"/>')
    s.append(f'<text x="{(左 + 寬 - 右) / 2}" y="{高 - 6}" text-anchor="middle" class="ax">輪次</text></svg>')
    return ('<div class="legend"><span><i class="b1" style="border-radius:50%"></i>保留</span>'
            '<span><i style="border-radius:50%;border:2px solid var(--ink2)"></i>放棄</span>'
            '<span><i class="b1" style="height:2px;vertical-align:4px;width:18px"></i>目前最佳</span></div>' + "".join(s))


中文狀態 = {"baseline": "基準", "keep": "保留", "discard": "放棄"}


def 名稱(r):
    return "基準" if r["iteration"] == 0 else f'第 {r["iteration"]} 輪'


def 表_各輪(輪):
    """章節三：每輪改了什麼、分數、決定，並連到當輪的 commit。"""
    return 表格(["輪次", "改了什麼", "CV AUC", "與當時最佳的差", "決定", "程式"], [
        [名稱(r), r["description"], f'{r["metric"]:.4f}', "–" if r["iteration"] == 0 else f'{float(r["delta"]):+.4f}', 中文狀態[r["status"]],
         ("html", f'<a href="{倉庫}/commit/{r["commit"]}" target="_blank" rel="noopener">{r["commit"]}</a>')] for r in 輪], 類別="rounds")


def 圖_ROC(t):
    """章節四：test set 的 ROC 曲線。"""
    邊, 左, 上 = 360, 62, 28
    x, y = (lambda v: 左 + 邊 * v), (lambda v: 上 + 邊 * (1 - v))
    s = [f'<svg viewBox="0 0 {左 + 邊 + 20} {上 + 邊 + 52}" role="img" style="max-width:480px">'
         '<text x="12" y="14" class="ax">敏感度（真的有病的人被抓到的比例）</text>']
    for v in 刻度(1):
        s.append(f'<line x1="{左}" x2="{左 + 邊}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/>'
                 f'<text x="{左 - 8}" y="{y(v) + 4:.1f}" text-anchor="end" class="ax">{v:.0%}</text>'
                 f'<text x="{x(v):.1f}" y="{y(0) + 18:.1f}" text-anchor="middle" class="ax">{v:.0%}</text>')
    s.append(f'<line x1="{x(0)}" y1="{y(0)}" x2="{x(1)}" y2="{y(1)}" class="ref"/>'
             f'<path class="l1" d="M{"L".join(f"{x(a):.1f},{y(b):.1f}" for a, b in t["ROC"])}"/>')
    # 每 10% 誤判率放一個感應區，顯示當時能抓到多少病人
    for k in range(1, 10):
        敏 = max(b for a, b in t["ROC"] if a <= k / 10 + 1e-9)
        s.append(f'<rect class="hit" tabindex="0" x="{x(k / 10) - 18:.1f}" y="{上}" width="36" height="{邊}" '
                 f'data-tip="誤判率不超過 {k * 10}% 時\n可以抓到 {敏:.0%} 的冠心病病人"/>')
    s.append(f'<text x="{左 + 邊 / 2}" y="{y(0) + 42:.1f}" text-anchor="middle" class="ax">誤判率（沒病的人被當成有病的比例）</text></svg>')
    return "".join(s)


def 圖_CV與test(輪, t):
    """章節四：CV 分數與 test 分數（含 95% CI）放在同一把尺上比較。"""
    佳 = max((r for r in 輪 if r["status"] == "keep"), key=lambda r: r["metric"])
    低, 頂, 左, 右, 寬, 高 = 0.60, 0.80, 190, 30, 760, 170
    x = lambda v: 左 + (寬 - 左 - 右) * (v - 低) / (頂 - 低)
    s = [f'<svg viewBox="0 0 {寬} {高}" role="img">']
    for k in range(5):
        v = 低 + 0.05 * k
        s.append(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="8" y2="128" class="grid"/><text x="{x(v):.1f}" y="146" text-anchor="middle" class="ax">{v:.2f}</text>')
    下, 上 = t["95%CI_DeLong"]
    列 = [("基準（CV）", 輪[0]["metric"], None, 9), ("最終模型（CV）", 佳["metric"], None, 9), ("最終模型（test）", t["AUC"], (下, 上), 1)]
    for i, (名, v, ci, 色) in enumerate(列):
        yy = 28 + i * 40
        s.append(f'<text x="{左 - 12}" y="{yy + 5}" text-anchor="end" class="lab">{名}</text>')
        if ci:
            s.append(f'<line x1="{x(ci[0]):.1f}" x2="{x(ci[1]):.1f}" y1="{yy}" y2="{yy}" class="l1"/>')
        s.append(f'<circle cx="{x(v):.1f}" cy="{yy}" r="6" class="s{色} ring"/><text x="{x(v):.1f}" y="{yy - 11}" text-anchor="middle" class="val">{v:.3f}</text>')
        字 = f"{名}\nAUC {v:.4f}" + (f"\n95% CI {ci[0]:.3f}–{ci[1]:.3f}" if ci else "")
        s.append(f'<rect class="hit" tabindex="0" x="0" y="{yy - 20}" width="{寬}" height="40" data-tip="{字}"/>')
    return "".join(s) + f'<text x="{(左 + 寬 - 右) / 2}" y="166" text-anchor="middle" class="ax">AUC（橫軸從 {低:.2f} 開始）</text></svg>'


def 說明(畫圖, 計算, 怎麼看, 結論):
    """每張圖表下面固定的三件事：由哪個程式產生、怎麼看、結論。"""
    連 = 程式連結(畫圖, 標籤) if callable(畫圖) else 畫圖
    算 = "、".join(程式連結(f, 標籤) if callable(f) else f for f in 計算)
    return (f'<div class="info"><p><b>產生程式：</b>{連}；數字來自 {算}</p>'
            f'<p><b>怎麼看：</b>{怎麼看}</p><p><b>結論：</b>{結論}</p></div>')


def 檔案連結(路徑, 找=None):
    """連到整個檔案；給「找」時會連到第一個出現這段文字的那一行。"""
    if not 找:
        return f'<a href="{倉庫}/blob/{標籤}/{路徑}" target="_blank" rel="noopener">{路徑}</a>'
    行 = next(i for i, l in enumerate((專案 / 路徑).read_text(encoding="utf-8").splitlines(), 1) if 找 in l)
    return f'<a href="{倉庫}/blob/{標籤}/{路徑}#L{行}" target="_blank" rel="noopener">{路徑} 第 {行} 行</a>'


def 主程式():
    sys.stdout.reconfigure(encoding="utf-8")
    q1, q2, 輪, t, 紀錄夾 = 讀結果()
    夾 = 紀錄夾.relative_to(專案).as_posix()
    佳 = max((r for r in 輪 if r["status"] == "keep"), key=lambda r: r["metric"])
    留, 棄 = (sum(r["status"] == k for r in 輪) for k in ("keep", "discard"))
    下, 上 = t["95%CI_DeLong"]
    進步 = 佳["metric"] - 輪[0]["metric"]
    選項, 圖塊 = [], []
    for 欄, 計數 in q1["分組計數"].items():
        選項.append(f'<option value="{欄}">{跳脫(欄位說明[欄])}</option>')
        圖 = 圖_分組分布(計數, 欄)
        圖塊 += [f'<div data-chart="{欄}-{k}" hidden>{圖[k]}</div>' for k in ("rate", "pct")]
    前完, 後完 = q2["完整列數"]["清理前"], q2["完整列數"]["清理後"]
    年 = {r["分段"]: r["CHD=1"] / (r["CHD=0"] + r["CHD=1"]) for r in q1["分組計數"]["age"] if r["CHD=0"] + r["CHD=1"]}
    章 = ["資料檢視", "清理前後", "autoresearch 各輪", "test 結果"]
    頁 = f"""
<h1>從健康檢查資料預測 10 年冠心病：最終模型的 test AUC 是 {t["AUC"]:.3f}</h1>
<p class="meta">Framingham 心臟研究教學資料，{q1["列數"]:,} 人｜報告產生時間 {datetime.now():%Y-%m-%d %H:%M}（台灣時間）｜
<a href="{倉庫}" target="_blank" rel="noopener">GitHub 專案</a>｜<a href="q1_descriptive_v1.html">完整描述性統計報告</a></p>
<div class="tiles">
<div class="tile"><span>test AUC（95% CI）</span><b>{t["AUC"]:.3f}</b><span>{下:.3f}–{上:.3f}</span></div>
<div class="tile"><span>10 年內發生冠心病</span><b>{q1["冠心病比例%"]}%</b><span>{q1["冠心病人數"]} 人</span></div>
<div class="tile"><span>清理改掉的數值</span><b>{q2["修改格數"]["不合理值改為缺值"]} 格</b><span>都是總膽固醇</span></div>
<div class="tile"><span>autoresearch</span><b>{len(輪) - 1} 輪</b><span>保留 {留}、放棄 {棄}</span></div></div>
<p>AUC 是「隨機挑一個有病、一個沒病的人，模型把有病的人排在前面」的機率：0.5 等於用猜的，1 是完全正確。
這個模型有預測力，但不足以單獨拿來做臨床判斷。</p>
<div class="ctl" role="tablist" aria-label="章節">{"".join(f'<button role="tab" data-tab="{i + 1}" aria-selected="false">{i + 1}. {c}</button>' for i, c in enumerate(章))}</div>

<div data-page="1">
<section class="card"><h2>1-1 哪些欄位有遺漏？</h2>{圖_原始遺漏(q1)}
{說明(圖_原始遺漏, [計算摘要], "長條越長，缺值的人越多。滑鼠移上去可以看比例。",
      f'{q1["列數"]:,} 人裡共缺 {q1["遺漏格數"]} 格，血糖占最多；完全沒缺的有 {q1["完整列數"]:,} 人。')}</section>
<section class="card"><h2>1-2 哪些人比較容易得冠心病？</h2>
<div class="ctl"><label>選擇欄位 <select id="var">{"".join(選項)}</select></label>
<span role="group" aria-label="顯示方式"><button data-kind="rate" aria-pressed="true">發生率</button> <button data-kind="pct" aria-pressed="false">兩組分布</button></span></div>
{"".join(圖塊)}
{說明(圖_分組分布, [分組計數], "先用下拉選單換欄位。「發生率」是每一段的人有多少比例得病，不到 20 人的段落不畫；「兩組分布」比較有病與沒病的人各落在哪一段。",
      f'年齡的差別很明顯：35–39 歲的發生率是 {年["35–<40"]:.1%}，65–69 歲是 {年["65–<70"]:.1%}。這是關聯，不代表因果。')}</section>
<section class="card"><h2>1-3 不合理或互相矛盾的數值</h2>{表_可疑值(q2)}
{說明(表_可疑值, [套用規則], "每一列是一項檢查，筆數是被挑出來的人數。同一個人可能被多項檢查挑到。",
      "真正不能採信的只有兩筆總膽固醇；其他極端值人體仍可能出現，矛盾的欄位也無法判斷是哪一欄錯，所以保留。")}</section></div>

<div data-page="2" hidden>
<section class="card"><h2>2-1 清理前後的整體變化</h2>{表_清理前後(q2)}
{說明(表_清理前後, [清理], "比較左右兩欄的數字。完整列數是 16 個欄位都有值的人數。",
      f'完整列數從 {前完:,} 變成 {後完:,}，只少 {前完 - 後完} 筆。清理動得很少，平均值幾乎不變。')}</section>
<section class="card"><h2>2-2 各欄位缺了多少，清理前後比較</h2>{圖_清理前後(q2)}
{說明(圖_清理前後, [清理], "灰色是清理前，藍色是清理後，數字是遺漏筆數。",
      f'只有總膽固醇從 {q2["各欄遺漏"]["totChol"]["清理前"]} 增加到 {q2["各欄遺漏"]["totChol"]["清理後"]} 筆，因為 600 和 696 改成了缺值。這一步沒有補值；補值在模型裡做，只用訓練資料計算。')}</section></div>

<div data-page="3" hidden>
<section class="card"><h2>3-1 每一輪的分數</h2>{圖_各輪(輪)}
{說明(圖_各輪, [檔案連結("evaluate.py", "分數 = cross_val_score"), 檔案連結("autoresearch/run_iteration.py", "狀態 = ")],
      "每個點是一輪，實心是保留、空心是放棄，藍線是目前最佳。縱軸只顯示 0.72–0.74，差距會被放大。",
      f'CV AUC 從 {輪[0]["metric"]:.4f} 升到 {佳["metric"]:.4f}，只增加 {進步:.4f}，不能說有明顯進步。更複雜的梯度提升樹和平滑曲線反而比較差。')}</section>
<section class="card"><h2>3-2 每一輪改了什麼？</h2>
<div class="ctl"><label>顯示 <select id="st"><option value="">全部輪次</option><option>保留</option><option>放棄</option></select></label></div>{表_各輪(輪)}
{說明(表_各輪, [檔案連結(f"{夾}/loop-results.tsv")], "「與當時最佳的差」是正的才保留。點最右邊的編號，可以看當輪改了哪幾行程式。",
      f'保留第 1 輪和第 {佳["iteration"]} 輪。最終模型把 logistic regression 和極端隨機樹的預測機率取平均。')}
<p class="note">規則：autoresearch 只能改 {檔案連結("model.py")}；{檔案連結("evaluate.py")} 鎖定後沒有改過；test set 在這個階段沒有使用。</p></section></div>

<div data-page="4" hidden>
<section class="card"><h2>4-1 對外報告的分數：test AUC {t["AUC"]:.3f}</h2>{圖_CV與test(輪, t)}
{說明(圖_CV與test, [檔案連結("final_test.py", "def delong區間"), 檔案連結("final_test.py", "def 評分")],
      "越靠右越好。藍色橫線是 95% 信賴區間，表示考慮抽樣誤差後，真正的 AUC 可能落在的範圍。",
      f'test AUC 是 {t["AUC"]:.3f}（95% CI {下:.3f}–{上:.3f}），比 CV 的 {佳["metric"]:.3f} 低。CV 分數被反覆用來挑模型，容易偏高，所以對外應該報 test 分數。')}</section>
<section class="card"><h2>4-2 抓到更多病人，要付出多少誤判？</h2>{圖_ROC(t)}
{說明(圖_ROC, [檔案連結("final_test.py", "roc_curve(t, p)")],
      "藍線越靠左上角越好，虛線等於用猜的。滑鼠移到圖上，可以看在某個誤判率下能抓到多少病人。",
      f'test 有 {t["test筆數"]} 人，其中 {t["test冠心病人數"]} 人有冠心病。曲線在虛線上方，表示有預測力；但想抓到大部分病人，就得接受不少誤判。')}</section>
<section class="card"><h2>限制</h2><p>這是單一社區的教學資料，不一定適用於台灣人。沒有用其他醫院或族群的資料驗證過。
test 的冠心病人數不多，所以信賴區間偏寬。</p></section></div>
<div class="ctl"><button id="prev">← 上一章</button><button id="next">下一章 →</button></div>"""
    腳本 = """
let page=1,kind='rate';const $=s=>[...document.querySelectorAll(s)],sel=document.getElementById('var');
function go(n,move){page=Math.min(4,Math.max(1,n));$('[data-page]').forEach(p=>p.hidden=+p.dataset.page!==page);
$('[data-tab]').forEach(b=>b.setAttribute('aria-selected',+b.dataset.tab===page));prev.disabled=page===1;next.disabled=page===4;
if(move){history.replaceState(null,'','#'+page);document.querySelector('[role=tablist]').scrollIntoView()}}
const prev=document.getElementById('prev'),next=document.getElementById('next');
$('[data-tab]').forEach(b=>b.onclick=()=>go(+b.dataset.tab,1));prev.onclick=()=>go(page-1,1);next.onclick=()=>go(page+1,1);
function draw(){$('[data-chart]').forEach(c=>c.hidden=c.dataset.chart!==sel.value+'-'+kind)}
sel.value='age';sel.onchange=draw;$('[data-kind]').forEach(b=>b.onclick=()=>{kind=b.dataset.kind;$('[data-kind]').forEach(x=>x.setAttribute('aria-pressed',x===b));draw()});draw();
document.getElementById('st').onchange=e=>$('.rounds tbody tr').forEach(r=>r.hidden=e.target.value&&r.cells[4].textContent!==e.target.value);
go(+location.hash.slice(1)||1);
"""
    (專案 / "docs" / "index.html").write_text(網頁("Framingham 冠心病預測：最終報告", 頁, 腳本), encoding="utf-8", newline="\n")
    print(f"最終報告已存成 docs/index.html；test AUC {t['AUC']:.4f}（{下:.4f}–{上:.4f}），CV {輪[0]['metric']:.4f} → {佳['metric']:.4f}")


if __name__ == "__main__":
    主程式()
