"""下載原始資料，並用 SHA-256 指紋確認檔案沒有被改過。

用法：python src/download_data.py
檔案已存在時不會重新下載或覆寫，只檢查指紋。
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

專案 = Path(__file__).resolve().parent.parent
原始檔 = 專案 / "data" / "framingham.csv"
網址 = ("https://raw.githubusercontent.com/GauravPadawe/Framingham-Heart-Study/"
      "43cda49873de043c4f155e7cde17d6be9a196d0a/framingham.csv")
# 2026-12-30 從上面網址下載時算出的指紋
正確指紋 = "2c0e57dc0361b420becf1facec0a054af06c420eae0ae2faf0fdc8591fadb018"


def 檢查原始檔():
    """回傳原始檔指紋；和下載時不同就停止程式。"""
    指紋 = hashlib.sha256(原始檔.read_bytes()).hexdigest()
    if 指紋 != 正確指紋:
        sys.exit(f"錯誤：{原始檔.name} 的內容和下載時不同，請刪除後重新下載。")
    return 指紋


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if 原始檔.exists():
        print("原始檔已存在，不重新下載。")
    else:
        原始檔.parent.mkdir(exist_ok=True)
        原始檔.write_bytes(urllib.request.urlopen(網址, timeout=60).read())
        print("下載完成。")
    print("SHA-256 指紋正確：", 檢查原始檔())
