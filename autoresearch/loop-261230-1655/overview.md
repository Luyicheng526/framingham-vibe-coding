# autoresearch 執行摘要

使用外掛 [uditgoenka/autoresearch](https://github.com/uditgoenka/autoresearch) v2.3.01 的 classic 模式。

| 設定 | 內容 |
|---|---|
| Goal | 提高預測 10 年冠心病（TenYearCHD）模型的 5-fold 交叉驗證 AUC |
| Scope | `model.py`（只能改這個檔案） |
| Metric | 5-fold CV 平均 AUC，越高越好 |
| Verify | `python evaluate.py` |
| Guard | `python guard.py`（評分程式與資料的指紋沒變、model.py 沒有讀檔） |
| Iterations | 8 |
| 其他 | `--no-fork`：不開多個分身同時試，讓每一輪都能照順序看懂 |

- 結果：保留 2 輪（第 1、5 輪），放棄 6 輪。
- CV AUC：0.735731（基準）→ 0.737571（第 5 輪），增加 0.0018，比各 fold 之間的標準差（0.0032）還小，**不能說有明顯進步**。
- 最有效的改變：① 與極端隨機樹取平均（+0.0012）② 加強正則化（+0.0006）。只有這兩項有進步。
- 最終模型：第 5 輪（commit `0873ec9`）。

每輪數字在 `loop-results.tsv`，各 fold 分數在 `fold_scores.log`。每一輪的程式都留在 git：
`git show <commit>` 可以看到當輪改了什麼；放棄的輪次之後都有一筆 Revert。
