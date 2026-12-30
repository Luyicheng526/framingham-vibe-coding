"""資料檢查規則：第 1 題（報告）和第 2 題（清理）共用同一份，避免兩邊標準不同。

所有界線都是事先寫死的固定數字，不是從資料算出來的平均或百分位數，
所以在切 train / test 之前套用，也不會把 test 的資訊帶進訓練。
"""
import pandas as pd

結果欄 = "TenYearCHD"
欄位說明 = {
    "male": "性別（1 = 男、0 = 女）",
    "age": "年齡（歲）",
    "education": "教育程度（1 高中肄業、2 高中畢業、3 專科或部分大學、4 大學）",
    "currentSmoker": "目前抽菸（1 = 是）",
    "cigsPerDay": "每天抽菸支數",
    "BPMeds": "正在吃降血壓藥（1 = 是）",
    "prevalentStroke": "曾中風（1 = 是）",
    "prevalentHyp": "有高血壓（1 = 是）",
    "diabetes": "有糖尿病（1 = 是）",
    "totChol": "總膽固醇（mg/dL）",
    "sysBP": "收縮壓（mmHg）",
    "diaBP": "舒張壓（mmHg）",
    "BMI": "身體質量指數（kg/m²）",
    "heartRate": "心率（次/分）",
    "glucose": "血糖（mg/dL）",
    "TenYearCHD": "10 年冠心病（1 = 是、0 = 否）",
}
類別欄 = ["male", "education", "currentSmoker", "BPMeds", "prevalentStroke",
       "prevalentHyp", "diabetes", "TenYearCHD"]
連續欄 = [c for c in 欄位說明 if c not in 類別欄]
合法編碼 = {c: {1, 2, 3, 4} if c == "education" else {0, 1} for c in 類別欄}

# 每條規則：代號、欄位、類型、說明、條件、決定（保留 / 改為缺值）、理由
規則 = [
    dict(代號="R1", 欄位="totChol", 類型="超出合理範圍", 說明="總膽固醇 ≥ 500 mg/dL",
         條件=lambda d: d.totChol >= 500, 決定="改為缺值",
         理由="只有 600 和 696 兩筆，和第三高的 464 之間有很大的空白；一般族群幾乎不會出現，"
            "又沒有病歷可以確認是罕見疾病還是登錄錯誤，所以不採用這個數字。"),
    dict(代號="R2", 欄位="sysBP", 類型="極端但可能", 說明="收縮壓 ≥ 250 mmHg",
         條件=lambda d: d.sysBP >= 250, 決定="保留",
         理由="同一人的舒張壓 135、也標記有高血壓，三個欄位互相吻合，比較像真的嚴重高血壓。"),
    dict(代號="R3", 欄位="BMI", 類型="極端但可能", 說明="BMI ≥ 50",
         條件=lambda d: d.BMI >= 50, 決定="保留",
         理由="重度肥胖的人確實會有這種數值，沒有證據說是打錯。"),
    dict(代號="R4", 欄位="heartRate", 類型="極端但可能", 說明="心率 < 50 或 > 120 次/分",
         條件=lambda d: (d.heartRate < 50) | (d.heartRate > 120), 決定="保留",
         理由="範圍是 44–143，人在休息、緊張或心律不整時都可能出現。"),
    dict(代號="R5", 欄位="glucose", 類型="極端但可能", 說明="血糖 < 54 mg/dL",
         條件=lambda d: d.glucose < 54, 決定="保留",
         理由="最低 40，偏低但仍可能；資料沒有寫抽血時間與檢體處理方式，無法判定是錯的。"),
    dict(代號="R6", 欄位="glucose", 類型="極端但可能", 說明="血糖 ≥ 300 mg/dL",
         條件=lambda d: d.glucose >= 300, 決定="保留",
         理由="這些人全部都標記有糖尿病，兩個欄位互相吻合。"),
    dict(代號="R7", 欄位="sysBP, diaBP", 類型="極端但可能", 說明="收縮壓減舒張壓 < 20 mmHg",
         條件=lambda d: d.sysBP - d.diaBP < 20, 決定="保留",
         理由="差距很小但收縮壓仍高於舒張壓，沒有違反定義；也無法判斷是哪一個數字有問題。"),
    dict(代號="R8", 欄位="sysBP, diaBP", 類型="欄位矛盾", 說明="收縮壓 ≤ 舒張壓",
         條件=lambda d: d.sysBP <= d.diaBP, 決定="改為缺值",
         理由="生理上不可能；檢查後 0 筆，所以沒有實際修改。"),
    dict(代號="R9", 欄位="currentSmoker, cigsPerDay", 類型="欄位矛盾", 說明="不抽菸但支數 > 0，或抽菸但支數 = 0",
         條件=lambda d: ((d.currentSmoker == 0) & (d.cigsPerDay > 0)) | ((d.currentSmoker == 1) & (d.cigsPerDay == 0)),
         決定="改為缺值", 理由="兩欄直接衝突時支數不可信；檢查後 0 筆，所以沒有實際修改。"),
    dict(代號="R10", 欄位="currentSmoker, cigsPerDay", 類型="遺漏有規律", 說明="有抽菸但支數空白",
         條件=lambda d: (d.currentSmoker == 1) & d.cigsPerDay.isna(), 決定="保留",
         理由="支數空白的人全部都是抽菸者，所以不能補成 0；維持缺值，留到模型裡再推估。"),
    dict(代號="R11", 欄位="prevalentHyp, BPMeds", 類型="欄位矛盾", 說明="吃降血壓藥卻標記沒有高血壓",
         條件=lambda d: (d.BPMeds == 1) & (d.prevalentHyp == 0), 決定="改為缺值",
         理由="和欄位定義（有治療就算高血壓）衝突；檢查後 0 筆，所以沒有實際修改。"),
    dict(代號="R12", 欄位="prevalentHyp, sysBP, diaBP", 類型="欄位矛盾", 說明="標記沒有高血壓，但血壓 > 140 或 > 90",
         條件=lambda d: (d.prevalentHyp == 0) & ((d.sysBP > 140) | (d.diaBP > 90)), 決定="保留",
         理由="定義檔沒有寫清楚用哪幾次量測判定高血壓，單次血壓高也不等於確診；無法判斷哪一欄錯，"
            "改掉會刪去真實資訊。"),
    dict(代號="R13", 欄位="prevalentHyp, sysBP, diaBP, BPMeds", 類型="欄位矛盾",
         說明="標記有高血壓，但血壓 < 140 且 < 90，也沒有用藥紀錄",
         條件=lambda d: (d.prevalentHyp == 1) & (d.sysBP < 140) & (d.diaBP < 90) & (d.BPMeds != 1), 決定="保留",
         理由="可能是過去診斷過、當天血壓正常；無法判斷是哪一欄有問題。"),
    dict(代號="R14", 欄位="diabetes, glucose", 類型="欄位矛盾", 說明="標記沒有糖尿病，但血糖 ≥ 126 mg/dL",
         條件=lambda d: (d.diabetes == 0) & (d.glucose >= 126), 決定="保留",
         理由="定義檔沒有寫是不是空腹血糖，單次偏高不能推翻糖尿病欄位。"),
    dict(代號="R15", 欄位="diabetes, glucose", 類型="欄位矛盾", 說明="標記有糖尿病，但血糖 < 70 mg/dL",
         條件=lambda d: (d.diabetes == 1) & (d.glucose < 70), 決定="保留",
         理由="接受治療的糖尿病人可能出現低血糖，兩欄可以同時成立。"),
]


def 套用規則(d):
    """回傳每條規則命中的筆數與列位置。"""
    return [{**{k: v for k, v in r.items() if k != "條件"},
             "列": d.index[r["條件"](d).fillna(False)].tolist()} for r in 規則]


def 檢查編碼(原文):
    """用純文字讀進來的資料，找出代表遺漏的寫法、特殊代碼與不合法編碼。"""
    輸出 = []
    for 欄 in 原文.columns:
        文字 = 原文[欄].str.strip()
        數字 = pd.to_numeric(文字, errors="coerce")
        非數字 = 文字[數字.isna()]
        輸出.append({
            "欄位": 欄,
            "NA文字": int((非數字 == "NA").sum()),
            "空白": int((非數字 == "").sum()),
            "其他文字": int((~非數字.isin(["NA", ""])).sum()),
            "負數": int((數字 < 0).sum()),
            "888或999": int(數字.isin([888, 999, 9999]).sum()),
            "值為9": int((數字 == 9).sum()),
            "值為99": int((數字 == 99).sum()),
            "值為0": int((數字 == 0).sum()) if 欄 in 連續欄 else None,
            "不合法編碼": int((~數字.dropna().isin(合法編碼[欄])).sum()) if 欄 in 類別欄 else None,
        })
    return 輸出
