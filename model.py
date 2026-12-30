"""模型定義。autoresearch 只能修改這個檔案。

這裡只描述「模型長什麼樣子」，不讀任何資料。
"""
from sklearn.ensemble import HistGradientBoostingClassifier


def 建立模型():
    """梯度提升樹：可直接處理缺值，也能自己學到非線性與交互作用。"""
    return HistGradientBoostingClassifier(
        learning_rate=0.03, max_iter=150, max_leaf_nodes=6, min_samples_leaf=40, l2_regularization=5, random_state=42,
    )
