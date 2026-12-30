"""最終測試：用全部 train 訓練 model.py 的模型，在 test set 上只評分一次。

用法：python final_test.py --rehearse   演練：只用 train 再切一份假的 test，確認程式能跑
     python final_test.py              正式：只能執行一次，結果存到 results/final_test.json
     python final_test.py --reproduce  重現：重算一次並和已存的結果比對，不會改寫結果
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm, rankdata
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split

from model import 建立模型

專案 = Path(__file__).parent
結果檔 = 專案 / "results" / "final_test.json"
預測檔 = 專案 / "results" / "final_test_predictions.csv"


def delong區間(y, p, 信心=0.95):
    """DeLong 法：直接從排名算出 AUC 的標準誤與信賴區間。"""
    正, 負 = p[y == 1], p[y == 0]
    m, n = len(正), len(負)
    全 = rankdata(np.r_[正, 負])
    v10 = (全[:m] - rankdata(正)) / n
    v01 = 1 - (全[m:] - rankdata(負)) / m
    auc = v10.mean()
    誤 = np.sqrt(v10.var(ddof=1) / m + v01.var(ddof=1) / n)
    z = norm.ppf(0.5 + 信心 / 2)
    return auc, 誤, max(0, auc - z * 誤), min(1, auc + z * 誤)


def bootstrap區間(y, p, 次數=2000):
    """重複抽樣法：重抽 2,000 次看 AUC 會怎麼變動，用來核對 DeLong 的結果。"""
    亂數, 分 = np.random.default_rng(42), []
    while len(分) < 次數:
        i = 亂數.integers(0, len(y), len(y))
        if 0 < y[i].sum() < len(y):
            分.append(roc_auc_score(y[i], p[i]))
    return np.percentile(分, [2.5, 97.5])


def 評分(train, test):
    X, y = train.drop(columns="TenYearCHD"), train["TenYearCHD"]
    p = 建立模型().fit(X, y).predict_proba(test.drop(columns="TenYearCHD"))[:, 1]
    t = test["TenYearCHD"].to_numpy()
    auc, 誤, 下, 上 = delong區間(t, p)
    assert abs(auc - roc_auc_score(t, p)) < 1e-9, "兩種 AUC 算法不一致"
    b下, b上 = bootstrap區間(t, p)
    fpr, tpr, _ = roc_curve(t, p)
    r = lambda v: round(float(v), 6)
    return {
        "test筆數": len(test), "test冠心病人數": int(t.sum()), "train筆數": len(train), "AUC": r(auc), "標準誤": r(誤),
        "95%CI_DeLong": [r(下), r(上)], "95%CI_bootstrap": [r(b下), r(b上)],
        "ROC": [[r(a), r(b)] for a, b in zip(fpr, tpr)],
    }, pd.DataFrame({"TenYearCHD": t, "預測機率": p.round(8)})


def 顯示(結果):
    print(f"test {結果['test筆數']} 筆（冠心病 {結果['test冠心病人數']} 人）")
    print(f"AUC = {結果['AUC']:.4f}")
    print("95% CI（DeLong）   = {:.4f} – {:.4f}".format(*結果["95%CI_DeLong"]))
    print("95% CI（bootstrap）= {:.4f} – {:.4f}".format(*結果["95%CI_bootstrap"]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    train = pd.read_csv(專案 / "data" / "split" / "train.csv")
    if "--rehearse" in sys.argv:
        a, b = train_test_split(train, test_size=0.2, random_state=1, stratify=train["TenYearCHD"])
        一, 二 = 評分(a, b)[0], 評分(a, b)[0]
        assert json.loads(json.dumps(一)) == 二, "兩次結果不同，無法重現"
        print("【演練】以下不是 test set 的結果，只用了 train：")
        顯示(一)
        sys.exit()
    重現 = "--reproduce" in sys.argv
    if 結果檔.exists() and not 重現:
        sys.exit("錯誤：test set 已經用過一次，不可再跑。要核對數字請用 --reproduce。")
    if 重現 and not 結果檔.exists():
        sys.exit("錯誤：還沒有正式結果可以比對。")
    結果, 預測 = 評分(train, pd.read_csv(專案 / "data" / "split" / "test.csv"))
    顯示(結果)
    if 重現:
        舊 = json.loads(結果檔.read_text(encoding="utf-8"))
        差 = max(abs(舊["AUC"] - 結果["AUC"]), *(abs(x - y) for k in ("95%CI_DeLong", "95%CI_bootstrap") for x, y in zip(舊[k], 結果[k])))
        if 差 >= 1e-5:
            sys.exit(f"重現失敗：最大差異 {差}")
        print("重現成功：和已存結果相同")
    else:
        結果["執行時間"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        結果檔.write_text(json.dumps(結果, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        預測.to_csv(預測檔, index=False, encoding="utf-8-sig", lineterminator="\n")
        print("結果已存成 results/final_test.json")
