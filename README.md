# 用 Framingham 資料預測 10 年冠心病

生物資訊學 Vibe coding 實作考題。整個專案用 Claude Code 完成。

**網頁報告**
- [最終互動報告](https://luyicheng526.github.io/framingham-vibe-coding/)（檔案：`docs/index.html`）
- [描述性統計報告](https://luyicheng526.github.io/framingham-vibe-coding/q1_descriptive_v1.html)（檔案：`docs/q1_descriptive_v1.html`）

## 主要結果

| 項目 | 結果 |
|---|---|
| 資料 | 4,240 人 × 16 欄，644 人（15.19%）10 年內發生冠心病 |
| 清理 | 2 格總膽固醇（600、696）改為缺值；完整列 3,658 → 3,657 |
| 基準 logistic regression | 5-fold CV AUC 0.7357 |
| 最終模型（autoresearch 跑 8 輪） | 5-fold CV AUC 0.7376 |
| **最終模型在 test set（只跑一次）** | **AUC 0.698，95% CI 0.651–0.746** |

autoresearch 的進步很小（+0.0018），不能說明顯優於基準模型。模型有預測力，但不足以用於臨床判斷。

## 資料來源

- 原始檔：[GauravPadawe/Framingham-Heart-Study](https://raw.githubusercontent.com/GauravPadawe/Framingham-Heart-Study/43cda49873de043c4f155e7cde17d6be9a196d0a/framingham.csv)，2026-12-30 下載，存成 `data/framingham.csv`，沒有修改（SHA-256 `2c0e57dc…fadb018`）
- 欄位定義：[FraminghamHeartStudy-description.pdf](https://pengdsci.github.io/datasets/FraminghamHeartStudy/FraminghamHeartStudy-description.pdf)

## 重跑指令

需要 Python 3.14。在專案資料夾裡依序執行：

```powershell
python -m pip install -r requirements.txt
python src/download_data.py          # 檢查原始檔沒有被改過
python src/q1_report.py              # 第 1 題報告（舊版還在時會另存成 v2）
python src/q2_clean.py               # 第 2 題清理
python src/split_data.py             # 切 train / test
python guard.py                      # 確認評分程式與資料沒有被改過
python evaluate.py                   # 5-fold CV，應得到 0.737571
python final_test.py --reproduce     # 重算 test 結果，和已存的結果比對
python src/q4_report.py              # 第 4 題最終報告
python src/check_report.py           # 檢查報告裡的連結
```

`final_test.py` 不加參數時只能執行一次；已經用過，再跑會被拒絕。

## 檔案位置

| 題目 | 檔案 |
|---|---|
| 文字回答 | [answers.md](answers.md) |
| 執行紀錄 | [logs/執行紀錄.md](logs/執行紀錄.md) |
| 第 1 題 | `src/q1_report.py`、`src/rules.py`、`docs/q1_descriptive_v1.html` |
| 第 2 題 | `src/q2_clean.py`、`QC/` |
| 第 3 題 | `model.py`、`evaluate.py`、`guard.py`、`final_test.py`、`autoresearch/loop-261230-1655/`；分支 `experiment/autoresearch` |
| 第 4 題 | `src/q4_report.py`、`docs/index.html` |
