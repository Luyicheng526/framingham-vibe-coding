"""模型定義。autoresearch 只能修改這個檔案。

這裡只描述「模型長什麼樣子」，不讀任何資料。
補缺值與標準化都放在 Pipeline 裡，交叉驗證時只會用當下的訓練部分去計算。
"""
from sklearn.compose import make_column_transformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler

連續欄 = ["age", "cigsPerDay", "totChol", "sysBP", "diaBP", "BMI", "heartRate", "glucose"]


def 建立模型():
    """連續欄位用平滑曲線（spline）表示，讓風險可以不是直線上升；其他欄位照舊。"""
    曲線 = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                       SplineTransformer(n_knots=4, degree=3, knots="uniform", extrapolation="linear"))
    其他 = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    return make_pipeline(
        make_column_transformer((曲線, 連續欄), remainder=其他),
        LogisticRegression(C=0.03, max_iter=1000),
    )
