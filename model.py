"""模型定義。autoresearch 只能修改這個檔案。

這裡只描述「模型長什麼樣子」，不讀任何資料。
補缺值與標準化都放在 Pipeline 裡，交叉驗證時只會用當下的訓練部分去計算。
"""
from sklearn.ensemble import ExtraTreesClassifier, VotingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler


def 加交互作用(X):
    """加上三個醫學上合理的組合：年齡×收縮壓、年齡×支數、性別×支數（輸入已標準化）。"""
    return X.assign(age_sysBP=X.age * X.sysBP, age_cigs=X.age * X.cigsPerDay, male_cigs=X.male * X.cigsPerDay)


def 建立模型():
    """兩個模型的預測機率取平均：logistic regression（直線關係）＋ 極端隨機樹（非線性）。"""
    直線 = make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        FunctionTransformer(加交互作用),
        LogisticRegression(C=0.03, max_iter=1000),
    ).set_output(transform="pandas")
    樹 = make_pipeline(
        SimpleImputer(strategy="median"),
        ExtraTreesClassifier(n_estimators=400, min_samples_leaf=15, max_features=0.5, random_state=42, n_jobs=-1),
    )
    return VotingClassifier([("logistic", 直線), ("trees", 樹)], voting="soft")
