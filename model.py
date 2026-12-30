"""模型定義。autoresearch 只能修改這個檔案。

這裡只描述「模型長什麼樣子」，不讀任何資料。
補缺值與標準化都放在 Pipeline 裡，交叉驗證時只會用當下的訓練部分去計算。
"""
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def 建立模型():
    """基準模型：中位數補值 → 標準化 → logistic regression。"""
    return make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(C=0.03, max_iter=1000),
    )
