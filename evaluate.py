"""評分程式：5-fold 交叉驗證，指標為 AUC（越高越好）。

寫好並 commit 之後不可再修改。只讀 data/split/train.csv，不會碰 test。
用法：python evaluate.py
標準輸出只有一個數字（5 個 fold 的平均 AUC），細節印在標準錯誤輸出。
"""
import sys
from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_val_score

from model import 建立模型

if __name__ == "__main__":
    sys.stderr.reconfigure(encoding="utf-8")
    d = pd.read_csv(Path(__file__).parent / "data" / "split" / "train.csv")
    X, y = d.drop(columns="TenYearCHD"), d["TenYearCHD"]
    assert X.shape[1] == 15, "應該有 15 個預測欄位"
    切法 = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    分數 = cross_val_score(建立模型(), X, y, cv=切法, scoring="roc_auc", error_score="raise")
    print("各 fold AUC：", " ".join(f"{s:.4f}" for s in 分數), f"｜標準差 {分數.std(ddof=1):.4f}", file=sys.stderr)
    print(f"{分數.mean():.6f}")
