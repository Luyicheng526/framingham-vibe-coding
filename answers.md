# 實作題文字回答

## 第 1 題　原始資料有哪些問題？

報告：[docs/q1_descriptive_v1.html](docs/q1_descriptive_v1.html)（程式：`src/q1_report.py`，檢查標準：`src/rules.py`）

原始資料有 4,240 筆 × 16 欄，沒有重複列。其中 644 人（15.19%）在 10 年內發生冠心病，兩組人數差很多。

**代表遺漏的值。** 遺漏一律寫成文字「NA」，沒有空白格、負數，也沒有 888、999 這類代碼。總共缺 645 格，分布在 7 個欄位：glucose 388、education 105、BPMeds 53、totChol 50、cigsPerDay 29、BMI 19、heartRate 1。完全沒有缺值的列有 3,658 筆。遺漏也不是平均發生的：cigsPerDay 缺值的 29 人全部都是抽菸者，所以不能把空白當成 0 支。

**超出合理範圍的值。** 總膽固醇有兩筆特別高（600 和 696 mg/dL），第三高只有 464，判定為可疑。收縮壓 295、BMI 56.8、心率 44 和 143、血糖 40 和 394 也很極端，但人體仍可能出現。

**互相矛盾的欄位。**
- 283 人標記沒有高血壓，血壓卻超過 140 或 90。
- 102 人標記有高血壓，血壓卻正常，也沒有用藥紀錄。
- 22 人標記沒有糖尿病，血糖卻 ≥ 126。
- 抽菸與支數、收縮壓與舒張壓、降血壓藥與高血壓這三組檢查後都沒有衝突。

**無法確認的事。** 每天剛好抽 9 支的有 130 人，8 支只有 11 人，像是把區間換算成單一數字，但定義檔沒有說明，原因未驗證。

## 第 2 題　怎麼清理？為什麼這樣決定？

程式：`src/q2_clean.py`｜清理後資料：[QC/framingham_clean_v1.csv](QC/framingham_clean_v1.csv)｜完整規則與理由：[QC/資料修改紀錄.md](QC/資料修改紀錄.md)｜逐格明細：[QC/逐格修改明細.csv](QC/逐格修改明細.csv)

原則是只有「不可能」或「無法採信」的值才改成缺值，極端但可能的值保留。

- **改為缺值**：總膽固醇 600 和 696 這兩格。它們和第三高的 464 差距很大，又沒有病歷可以確認。
- **保留**：收縮壓 295（舒張壓與高血壓欄位互相吻合）、BMI ≥ 50、心率與血糖的極端值。血壓與高血壓、血糖與糖尿病的矛盾也保留，因為無法判斷是哪一欄錯。
- **遺漏標記**：645 格文字「NA」統一成空白格，意思不變。

| | 清理前 | 清理後 |
|---|---|---|
| 完整列數 | 3,658 | 3,657 |
| 遺漏格數 | 645 | 647 |

改了兩格，完整列卻只少一筆，因為其中一人的教育程度本來就缺。這一步沒有補值也沒有刪列，補值留到第 3 題的模型裡做。

## 第 3 題　用 autoresearch 改進預測模型

- 程式：`model.py`（模型）、`evaluate.py`（評分，鎖定後沒有改過）、`guard.py`（守門）、`final_test.py`（最終測試）
- 設定與每輪紀錄：[autoresearch/loop-261230-1655/overview.md](autoresearch/loop-261230-1655/overview.md)、[autoresearch/loop-261230-1655/loop-results.tsv](autoresearch/loop-261230-1655/loop-results.tsv)
- 分支：`experiment/autoresearch`，完成後合併回 `main`

共跑 8 輪，保留 2 輪、放棄 6 輪。最終模型是 logistic regression 和極端隨機樹的預測機率取平均。

| | AUC |
|---|---|
| 基準 logistic regression（5-fold CV） | 0.7357 |
| 最終模型（5-fold CV） | 0.7376 |
| **最終模型（test set，只跑一次）** | **0.698，95% CI 0.651–0.746** |

CV 只進步 0.0018，比各 fold 之間的差異還小，所以不能說 autoresearch 讓模型明顯變好。test 分數比 CV 低約 0.04，但 CI 很寬，可能是抽樣運氣，也可能有部分是挑模型造成的 CV 偏高，這份資料無法分辨。

### 簡答一：CV 分數和 test 分數，哪一個適合對外報告？

**test 分數。** CV 分數在 8 輪裡被反覆拿來挑模型，留下來的本來就是「在這份 CV 上剛好比較高」的版本，所以容易偏樂觀。test set 從頭到尾沒有參與挑選，只用一次，比較接近模型遇到新病人的表現。報告時要一起寫 95% CI，因為 test 只有 848 人，其中 129 人有冠心病，數字本身有不小的誤差。

### 簡答二：缺值推估為什麼不能在切 train / test 之前做？

因為補值要用到其他人的資料。例如用中位數補血糖，如果在切開之前算，中位數就包含了 test 的人，等於訓練時偷看了考題，這叫資料洩漏，會讓分數不可信。正確做法是先切開，只用 train 算出中位數，再拿同一個數字去補 test。本專案把補值放在 Pipeline 裡，交叉驗證的每個 fold 也各自只用當下的訓練部分計算。

第 2 題把 600、696 改成缺值是在切開之前做的，這沒有洩漏問題，因為用的是固定界線（≥ 500），沒有用 test 的資料計算任何數字。

## 第 4 題　最終互動網頁報告

報告：<https://luyicheng526.github.io/framingham-vibe-coding/>（檔案 [docs/index.html](docs/index.html)，程式 `src/q4_report.py`）

依序分成四章：資料檢視、清理前後、autoresearch 各輪、test 結果。每張圖表下方都有產生程式（檔名與行號，連到 GitHub）、怎麼看、結論。互動功能有章節切換、欄位下拉選單、輪次篩選和滑鼠提示。報告裡的分析數字都由程式從 `results/` 和 autoresearch 紀錄讀進來。

## 第 5 題　GitHub

- 專案網址：<https://github.com/Luyicheng526/framingham-vibe-coding>
- 實驗分支：<https://github.com/Luyicheng526/framingham-vibe-coding/tree/experiment/autoresearch>

## 加分題　講義與 draft PR

- PR：<https://github.com/Luyicheng526/framingham-vibe-coding/pull/1>（分支 `docs/handout`，講義在 `handout/教學講義.md`）
- 為什麼不直接推到 main：main 是老師會看、網頁也直接發布的正式版本。先放在分支並開 draft PR，可以逐行檢查、留言討論，有問題就在分支上修，確認沒問題才合併。

## 反思

（這一段請自己寫。`logs/執行紀錄.md` 裡「出過的錯」和「核對」記了實際發生的事，可以當素材。）
