"""第 2 題：依 rules.py 清理資料，另存到 QC/，原始檔完全不動。

用法：python src/q2_clean.py
輸出：QC/framingham_clean_v1.csv   清理後資料
     QC/逐格修改明細.csv          每一個被改的格子
     QC/可疑值清單.csv            所有被規則挑出的列（含決定保留的）
     QC/資料修改紀錄.md           說明文件
     results/q2_summary.json     清理前後的數字
"""
import json
import sys

import pandas as pd

from charts import 專案
from download_data import 原始檔, 檢查原始檔
from rules import 套用規則, 欄位說明

清理檔 = 專案 / "QC" / "framingham_clean_v1.csv"
目標欄 = {"R1": ["totChol"], "R8": ["sysBP", "diaBP"], "R9": ["cigsPerDay"], "R11": ["BPMeds"]}


def 清理(原文):
    """在「文字版」資料上修改，沒動到的格子會和原始檔一字不差。"""
    數值 = 原文.apply(pd.to_numeric, errors="coerce")
    新, 明細 = 原文.copy(), []

    def 改(列, 欄, 新值, 代號, 類型, 理由):
        明細.append({"原始檔行號": 列 + 2, "資料列序": 列 + 1, "欄位": 欄, "原值": 原文.at[列, 欄],
                   "新值": 新值, "規則": 代號, "修改類型": 類型, "理由": 理由})
        新.at[列, 欄] = 新值

    # 步驟一：不合理值改為缺值（只處理決定為「改為缺值」的規則）
    命中 = 套用規則(數值)
    for r in 命中:
        if r["決定"] == "改為缺值":
            for 列 in r["列"]:
                for 欄 in 目標欄[r["代號"]]:
                    改(列, 欄, "", r["代號"], "不合理值改為缺值", r["理由"])
    # 步驟二：遺漏的寫法統一，文字 NA 改成空白格（意思不變）
    for 欄 in 原文.columns:
        for 列 in 原文.index[原文[欄].str.strip() == "NA"]:
            改(列, 欄, "", "M1", "遺漏標記統一", "原本就是遺漏，只把文字 NA 改成空白格")
    return 新, pd.DataFrame(明細), 命中, 數值


def 主程式():
    sys.stdout.reconfigure(encoding="utf-8")
    前指紋 = 檢查原始檔()
    原文 = pd.read_csv(原始檔, dtype=str, keep_default_na=False)
    新, 明細, 命中, 前 = 清理(原文)
    新.to_csv(清理檔, index=False, lineterminator="\n")
    明細.to_csv(專案 / "QC" / "逐格修改明細.csv", index=False, encoding="utf-8-sig", lineterminator="\n")

    清單 = [{"規則": r["代號"], "類型": r["類型"], "檢查內容": r["說明"], "決定": r["決定"], "原始檔行號": i + 2,
           "數值": "；".join(f"{c.strip()}={原文.at[i, c.strip()]}" for c in r["欄位"].split(","))} for r in 命中 for i in r["列"]]
    pd.DataFrame(清單).to_csv(專案 / "QC" / "可疑值清單.csv", index=False, encoding="utf-8-sig", lineterminator="\n")

    # 自我核對：重新讀清理檔，逐格和原始檔比，差異必須和明細完全一致
    重讀 = pd.read_csv(清理檔, dtype=str, keep_default_na=False)
    assert 重讀.shape == 原文.shape, "列數或欄數不一致"
    差異 = {(i, c) for c in 原文.columns for i in 原文.index[原文[c] != 重讀[c]]}
    assert 差異 == {(r["資料列序"] - 1, r["欄位"]) for r in 明細.to_dict("records")}, "差異和明細不一致"
    assert 檢查原始檔() == 前指紋

    後 = pd.read_csv(清理檔)
    不合理 = 明細[明細["修改類型"] == "不合理值改為缺值"]
    數字 = {
        "列數": len(後), "完整列數": {"清理前": len(前.dropna()), "清理後": len(後.dropna())},
        "遺漏格數": {"清理前": int(前.isna().sum().sum()), "清理後": int(後.isna().sum().sum())},
        "修改格數": {"不合理值改為缺值": len(不合理), "遺漏標記統一": int((明細["修改類型"] == "遺漏標記統一").sum())},
        "各欄遺漏": {c: {"清理前": int(前[c].isna().sum()), "清理後": int(後[c].isna().sum())} for c in 前.columns},
        "totChol": {k: {"平均": round(float(x.totChol.mean()), 3), "標準差": round(float(x.totChol.std()), 3), "最大": float(x.totChol.max())}
                    for k, x in (("清理前", 前), ("清理後", 後))},
        "不合理值明細": 不合理[["原始檔行號", "欄位", "原值", "規則"]].to_dict("records"),
        "可疑值規則": [{**{k: r[k] for k in ("代號", "類型", "說明", "決定", "理由")}, "筆數": len(r["列"])} for r in 命中],
    }
    (專案 / "results" / "q2_summary.json").write_text(json.dumps(數字, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    寫紀錄(數字)
    print(f"完整列數：清理前 {數字['完整列數']['清理前']:,} → 清理後 {數字['完整列數']['清理後']:,}")
    print(f"遺漏格數：清理前 {數字['遺漏格數']['清理前']} → 清理後 {數字['遺漏格數']['清理後']}")
    print("修改格數：", 數字["修改格數"])
    print("不合理值：", 數字["不合理值明細"])
    print("totChol：", 數字["totChol"])
    print(f"自我核對通過：逐格比對的 {len(差異)} 個差異和明細完全一致，原始檔未變動")


def 寫紀錄(n):
    """把清理的決定與數字寫成說明文件。"""
    前, 後 = n["完整列數"]["清理前"], n["完整列數"]["清理後"]
    行 = ["# 資料修改紀錄", "", "本檔由 `src/q2_clean.py` 產生，規則定義在 `src/rules.py`。", "",
         "- 輸入：`data/framingham.csv`（原始檔，未修改）", "- 輸出：`QC/framingham_clean_v1.csv`",
         "- 每一格的修改：`QC/逐格修改明細.csv`；所有可疑值（含保留的）：`QC/可疑值清單.csv`", "",
         "## 清理前後比較", "", "| 項目 | 清理前 | 清理後 |", "|---|---|---|",
         f"| 總列數 | {n['列數']:,} | {n['列數']:,} |", f"| 完整列數（16 欄都有值） | {前:,} | {後:,} |",
         f"| 遺漏格數 | {n['遺漏格數']['清理前']} | {n['遺漏格數']['清理後']} |",
         f"| 總膽固醇最大值 | {n['totChol']['清理前']['最大']:g} | {n['totChol']['清理後']['最大']:g} |", "",
         f"遺漏增加 {n['遺漏格數']['清理後'] - n['遺漏格數']['清理前']} 格，完整列只少 {前 - 後} 筆："
         "其中一人（原始檔第 3162 行）的教育程度本來就缺，早已不是完整列。", "",
         "## 遺漏值怎麼處理", "",
         f"- 原始檔的文字「NA」共 {n['修改格數']['遺漏標記統一']} 格，統一改成空白格，意思不變。",
         "- **這一步不補值，也不刪列。** 補值要用到其他人的資料；如果在切 train / test 之前補，test 的資訊會混進訓練。"
         "所以補值放在第 3 題的模型 Pipeline 裡，只用訓練資料計算。",
         "- 刪掉有缺值的列會少掉一成多的人，而且遺漏不是平均發生的，可能造成偏差，所以不刪。", "",
         "## 每種可疑值保留或改為缺值的理由", "", "原則：只有「不可能」或「無法採信」才改為缺值；極端但可能的值保留。", "",
         "| 規則 | 類型 | 檢查內容 | 筆數 | 決定 | 理由 |", "|---|---|---|---|---|---|"]
    行 += [f"| {r['代號']} | {r['類型']} | {r['說明']} | {r['筆數']} | {r['決定']} | {r['理由']} |" for r in n["可疑值規則"]]
    行 += ["", "## 實際改掉的不合理值", "", "| 原始檔行號 | 欄位 | 原值 | 新值 | 規則 |", "|---|---|---|---|---|"]
    行 += [f"| {r['原始檔行號']} | {r['欄位']} | {r['原值']} | 空白 | {r['規則']} |" for r in n["不合理值明細"]]
    (專案 / "QC" / "資料修改紀錄.md").write_text("\n".join(行) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    主程式()
