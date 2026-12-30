"""第 3 題準備：把清理後資料切成 80% train、20% test（只切一次，固定亂數種子）。

用法：python src/split_data.py
"""
import sys

import pandas as pd
from sklearn.model_selection import train_test_split

from charts import 專案

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = pd.read_csv(專案 / "QC" / "framingham_clean_v1.csv")
    # stratify：讓兩份資料的冠心病比例相同
    train, test = train_test_split(d, test_size=0.2, random_state=42, stratify=d["TenYearCHD"])
    夾 = 專案 / "data" / "split"
    夾.mkdir(exist_ok=True)
    for 名, x in (("train", train), ("test", test)):
        x.sort_index().to_csv(夾 / f"{名}.csv", index=False, lineterminator="\n")
        print(f"{名}：{len(x):,} 筆，冠心病 {int(x.TenYearCHD.sum())} 人（{x.TenYearCHD.mean() * 100:.2f}%）")
    assert not set(train.index) & set(test.index), "train 和 test 有重複的人"
