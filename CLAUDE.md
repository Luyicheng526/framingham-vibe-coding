# 專案規則（Claude Code 每次開啟都會先讀這份）

主題：用 Framingham 心臟研究教學資料預測 10 年冠心病風險（TenYearCHD）。

## 一定要遵守

1. **不改原始資料**：`data/framingham.csv` 只能讀，不能改、不能覆寫、不能重新存檔。清理後的資料一律另存到 `QC/`。
2. **留紀錄**：每完成一題，就在 `logs/執行紀錄.md` 最後面附加一筆（時間、做了什麼、指令、結果、怎麼核對），然後 commit。舊紀錄不刪改。
3. **不編造**：數字必須來自程式輸出。沒有實際執行或核對過的事，寫「未驗證」。
4. 程式註解與輸出訊息使用繁體中文。
5. 報告改版時另存新檔（v1、v2…），不覆蓋舊版。
6. `.env`、金鑰、密碼不可進版控，也不可寫進程式。

## 第 3 題（autoresearch）額外規則

- `evaluate.py` 寫好 commit 之後不可再改；autoresearch 只能改 `model.py`。
- `data/split/test.csv` 在選定最終模型之前不可讀取，最後只用 `final_test.py` 跑一次。
- 補缺值、標準化等會「從資料學數字」的步驟，都要放在 Pipeline 裡，只用訓練資料學。

## 資料夾

| 位置 | 內容 |
|---|---|
| `data/` | 原始資料（唯讀）與 train / test 切分 |
| `src/` | 下載、報告、清理、切分的程式 |
| `QC/` | 清理後資料、修改紀錄、逐格明細 |
| `results/` | 程式算出的數字（JSON） |
| `autoresearch/` | autoresearch 每輪紀錄 |
| `docs/` | 網頁報告（GitHub Pages 使用） |
| `logs/` | 執行紀錄 |

## 環境

Python 3.14；套件版本見 `requirements.txt`。scikit-learn 固定 1.7.2，不要升級（新版會被這台 Windows 的防護擋下）。
