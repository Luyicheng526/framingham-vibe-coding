"""模型定義。autoresearch 只能修改這個檔案。

這裡只描述「模型長什麼樣子」，不讀任何資料。
補缺值與標準化都放在 Pipeline 裡，交叉驗證時只會用當下的訓練部分去計算。
"""
import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler


def 取對數(X):
    """血糖、收縮壓等欄位右邊拖很長的尾巴，取 log 讓極端值的影響變小（0/1 欄位只是換刻度，不影響）。"""
    return np.log1p(X)


def 建立模型():
    """目前最佳：中位數補值 → 取 log → 標準化 → logistic regression。"""
    return make_pipeline(
        SimpleImputer(strategy="median"),
        FunctionTransformer(取對數),
        StandardScaler(),
        LogisticRegression(C=0.03, max_iter=1000),
    )
