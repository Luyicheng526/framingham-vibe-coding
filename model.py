"""模型定義。autoresearch 只能修改這個檔案。

這裡只描述「模型長什麼樣子」，不讀任何資料。
補缺值與標準化都放在 Pipeline 裡，交叉驗證時只會用當下的訓練部分去計算。
"""
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, VotingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def 建立模型():
    """三個模型的預測機率取平均：logistic regression ＋ 極端隨機樹 ＋ 梯度提升樹。"""
    直線 = make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(C=0.03, max_iter=1000),
    )
    樹 = make_pipeline(
        SimpleImputer(strategy="median"),
        ExtraTreesClassifier(n_estimators=400, min_samples_leaf=15, max_features=0.5, random_state=42, n_jobs=-1),
    )
    提升 = HistGradientBoostingClassifier(
        learning_rate=0.03, max_iter=100, max_leaf_nodes=4, min_samples_leaf=40, l2_regularization=5, random_state=42,
    )
    return VotingClassifier([("logistic", 直線), ("trees", 樹), ("boosting", 提升)], voting="soft")
