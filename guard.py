"""autoresearch 的守門程式：每一輪都要通過，否則那一輪作廢。

用法：python guard.py --lock   （實驗開始前執行一次，記下檔案指紋）
     python guard.py          （每一輪檢查）
"""
import hashlib
import json
import re
import sys
from pathlib import Path

專案 = Path(__file__).parent
鎖定檔 = 專案 / "autoresearch" / "lock.json"
不可改 = ["evaluate.py", "guard.py", "final_test.py", "data/framingham.csv", "data/split/train.csv", "data/split/test.csv"]


def 指紋():
    # test.csv 在這裡只計算檔案指紋，不解讀內容
    return {f: hashlib.sha256((專案 / f).read_bytes()).hexdigest() for f in 不可改}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--lock" in sys.argv:
        if 鎖定檔.exists():
            sys.exit("錯誤：已經鎖定過，不可重新鎖定。")
        鎖定檔.parent.mkdir(exist_ok=True)
        鎖定檔.write_text(json.dumps(指紋(), indent=1), encoding="utf-8", newline="\n")
        print("已鎖定", len(不可改), "個檔案")
        sys.exit()
    原 = json.loads(鎖定檔.read_text(encoding="utf-8"))
    變動 = [f for f, h in 指紋().items() if 原[f] != h]
    if 變動:
        sys.exit(f"守門失敗：這些檔案被改過 {變動}")
    程式 = (專案 / "model.py").read_text(encoding="utf-8")
    if re.search(r"read_csv|open\(|test\.csv|split/", 程式):
        sys.exit("守門失敗：model.py 不可以讀取任何資料檔")
    print("守門通過")
