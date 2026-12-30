"""autoresearch 每一輪的固定步驟：commit → 評分 → 守門 → 保留或放棄 → 記錄。

用法：python autoresearch/run_iteration.py <紀錄資料夾> <輪次> "<這一輪改了什麼>"
第 0 輪是基準，只評分、不 commit。改 model.py 的內容由 Claude 決定，這支程式只負責公平地執行與記錄。
"""
import subprocess
import sys
from datetime import datetime
from pathlib import Path

欄 = ["iteration", "timestamp", "commit", "metric", "delta", "guard", "guard-metric", "status", "description"]


def 跑(*指令):
    return subprocess.run(指令, capture_output=True, text=True, encoding="utf-8")


sys.stdout.reconfigure(encoding="utf-8")
夾, 輪, 說明 = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
表, 細 = 夾 / "loop-results.tsv", 夾 / "fold_scores.log"
if 輪 == 0:
    表.write_text("# metric_direction: higher_is_better\n" + "\t".join(欄) + "\n", encoding="utf-8", newline="\n")
    最佳 = None
else:
    舊 = [r.split("\t") for r in 表.read_text(encoding="utf-8").splitlines()[2:]]
    最佳 = max(float(r[3]) for r in 舊 if r[7] in ("baseline", "keep"))
    if not 跑("git", "diff", "--name-only", "--", "model.py").stdout.strip():
        sys.exit("這一輪沒有修改 model.py")
    跑("git", "add", "model.py")
    c = 跑("git", "commit", "-m", f"experiment: 第 {輪} 輪 {說明}\n\nCo-Authored-By: Claude <noreply@anthropic.com>")
    assert c.returncode == 0, c.stderr
版本 = 跑("git", "rev-parse", "--short", "HEAD").stdout.strip()
# 評分與守門互不相干，同時執行
評 = subprocess.Popen([sys.executable, "evaluate.py"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
守 = 跑(sys.executable, "guard.py")
出, 錯 = 評.communicate()
守過 = 守.returncode == 0
try:
    分 = float(出)
    狀態 = "baseline" if 輪 == 0 else "keep" if 守過 and 分 > 最佳 else "discard"
except ValueError:
    分, 狀態 = float("nan"), "crash"
差 = 0.0 if 輪 == 0 or 分 != 分 else 分 - 最佳
if 狀態 in ("discard", "crash"):
    r = 跑("git", "revert", "HEAD", "--no-edit")
    assert r.returncode == 0, r.stderr
列 = [輪, datetime.now().strftime("%Y-%m-%dT%H:%M:%S"), 版本, f"{分:.6f}", f"{差:+.6f}", "pass" if 守過 else "fail", "-", 狀態, 說明]
with 表.open("a", encoding="utf-8", newline="\n") as f:
    f.write("\t".join(map(str, 列)) + "\n")
with 細.open("a", encoding="utf-8", newline="\n") as f:
    f.write(f"第 {輪} 輪（{狀態}）{錯.strip()}\n")
print("\t".join(map(str, 列)))
print(錯.strip()[-600:], 守.stdout.strip(), 守.stderr.strip())
