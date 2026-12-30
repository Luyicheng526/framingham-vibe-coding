"""檢查網頁報告的連結。

用法：python src/check_report.py            檢查行號與本機檔案
     python src/check_report.py --online   另外實際連線，確認每個網址都打得開
"""
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from charts import 專案, 倉庫


def 檢查本機(頁, 連結):
    """GitHub 連結：檔案要存在該版本裡，行號不可超出範圍，函式連結的第一行必須是 def。"""
    錯 = []
    for u in 連結:
        if m := re.fullmatch(re.escape(倉庫) + r"/blob/([^/]+)/([^#]+)(?:#L(\d+)(?:-L(\d+))?)?", u):
            版, 檔, 起, 訖 = m.groups()
            r = subprocess.run(["git", "show", f"{版}:{檔}"], cwd=專案, capture_output=True)
            行 = r.stdout.decode("utf-8", "replace").splitlines()
            if r.returncode or (訖 or 起) and int(訖 or 起) > len(行):
                錯.append(u)
            elif 訖 and not 行[int(起) - 1].startswith("def "):
                錯.append(u + "（第一行不是函式）")
        elif m := re.fullmatch(re.escape(倉庫) + r"/commit/(\w+)", u):
            if subprocess.run(["git", "cat-file", "-e", m[1]], cwd=專案, capture_output=True).returncode:
                錯.append(u)
        elif not u.startswith("http") and not (專案 / "docs" / u).exists():
            錯.append(u)
    return 錯


def 連線(u):
    try:
        return u, urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "link-check"}), timeout=30).status
    except Exception as e:
        return u, str(e)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    失敗, 全部 = [], set()
    for 名 in ("index.html", "q1_descriptive_v1.html"):
        頁 = (專案 / "docs" / 名).read_text(encoding="utf-8")
        連結 = set(re.findall(r'href="([^"#][^"]*)"', 頁))
        錯 = 檢查本機(頁, 連結)
        print(f"{名}：{len(連結)} 個不同的連結，本機檢查錯誤 {len(錯)} 個")
        失敗 += 錯
        全部 |= {u.split("#")[0] for u in 連結 if u.startswith("http")}
    if "--online" in sys.argv:
        with ThreadPoolExecutor(4) as 池:
            壞 = [r for r in 池.map(連線, sorted(全部)) if r[1] != 200]
        print(f"線上檢查 {len(全部)} 個網址，打不開 {len(壞)} 個")
        失敗 += 壞
    if 失敗:
        sys.exit("失敗：" + "\n".join(map(str, 失敗)))
    print("連結檢查通過")
