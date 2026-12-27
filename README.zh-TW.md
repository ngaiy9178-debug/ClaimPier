# <img src="claimpier/web/mark.svg" width="35" alt=""> ClaimPier

**逐句查核 AI 回答，找出每句話的原文依據。**

[English](README.md) · [简体中文](README.zh-CN.md) · [判斷方法](docs/METHOD.md) · [API](docs/API.md) · [評測紀錄](docs/EVALUATION.md) · [參與開發](CONTRIBUTING.md)

AI 有時說對了內容，卻把引用標到另一份資料。例如[內建範例](examples/tidedb.zh-TW.json)裡，它引用價格表來說明開源授權條款。ClaimPier 會把價格表和真正寫明授權條款的第 3 份資料一起列出來，讓你核對。

![AI 回答每月可查詢 8000 次，原文寫 5000 次。右側報告同時標出數值矛盾、引用錯誤及缺少佐證。](docs/images/audit-zh-TW.png)

## 快速開始

**Windows x64 免安裝版**已經包含預設模型和執行環境。完整解壓縮後，按兩下 `Start-ClaimPier.cmd`。瀏覽器會自動打開本機工作台。[Windows 說明](docs/WINDOWS.md)

**從原始碼執行**需要 Python 3.10 以上版本。建議先啟用虛擬環境，再從專案根目錄執行下列指令。

```sh
python -m pip install .
python -m claimpier fetch
python -m claimpier serve --open
```

首次下載約 355 MB 的模型和分詞器並檢查檔案完整性。之後可離線使用 CPU 推論，無需 API 金鑰。服務只在本機運作。若要指定繁體中文，可開啟 `http://127.0.0.1:8765/?lang=zh-TW`。按 Ctrl+C 即可停止服務。

也可以先執行 `python -m claimpier serve --model rules --open` 體驗介面。這種模式不需安裝相依套件或下載模型，只會比對文字及部分數值和頻率差異。

## 建議先看這三句

1. 展開第 2 句。AI 寫每月可以查詢 **8000** 次，原文寫的是 **5000** 次。點「查看原文」可核對上下文。
2. 展開第 3 句。授權條款寫在資料 3，回答卻引用資料 2。按「套用並查核」只會變更引用編號。你也可以復原這次變更。
3. 展開第 4 句。資料沒有提到是否提供全天候電話客服，這時需要補充佐證。

<details>
<summary>查看引用修正範例及模型分數</summary>

<img src="docs/images/citation-zh-TW.png" alt="工作台建議將引用從資料 2 改為資料 3，列出兩段原文並顯示推論分數" width="680">

</details>

## 查核自己的回答

點「新增」，貼上回答並加入參考資料。也可匯入 TXT、Markdown 或整組 JSON。引用格式支援 `[1]`、`[A, B]` 或 `【1】`。輸入內容只傳給本機服務，應用程式不會保留輸入紀錄。匯出的報告含有原文片段，請妥善保存。

每句話有兩種判斷。**佐證關係**會區分有原文支持、與原文矛盾、佐證不足和資料分歧。**引用關係**則檢查來源是否正確，找出缺少引用、引用錯誤、編號不存在和部分引用無據等問題。

## 串接 Python 或持續整合

```python
from claimpier import Auditor

auditor = Auditor()
result = auditor.audit({
    "answer": "地圖可以匯出 [2]。",
    "sources": [
        {"id": "1", "title": "手冊", "text": "地圖可以匯出。"},
        {"id": "2", "title": "價格表", "text": "試用期為 30 天。"},
    ],
})
row = result["claims"][0]
print(row["verdict"], row["attribution"], row["suggestion"])
# supported misattributed 1
```

```sh
claimpier audit examples/tidedb.zh-TW.json --format markdown
claimpier batch examples/batch.jsonl --strict > reports.jsonl
```

使用 `--strict` 時，全部通過回傳 `0`，有待複核的項目回傳 `1`，輸入或執行錯誤回傳 `2`。範例刻意保留錯誤，第二條指令應回傳 `1`。詳見 [JSON 格式及本機 HTTP 介面](docs/API.md)。

## 如何解讀結果

程式用 BM25 檢索相關段落，透過[多語言 mDeBERTa 模型](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli)判斷原文是否支持說法，再檢查數字和關鍵用詞。每個結果都可以查看來源編號、原文、字元位置和判斷依據。

在專案手寫的 72 組中英文句對裡，預設模型與規則判對了 55 組。在 8 個多份資料的情境中，25 句有 22 句同時判對佐證與引用。另有 [6 個繁中情境](benchmarks/rag.zh-TW.jsonl)，24 句裡有 22 句同時判對。這些小型測試也用來改進程式，無法代表真實業務的準確度。詳見[評測紀錄和失敗案例](docs/EVALUATION.md)。

想在自己的電腦重跑繁中測試，可在原始碼根目錄執行 `python -m benchmarks.rag --input benchmarks/rag.zh-TW.jsonl`。也可沿用範例格式，替換成自己標註的問題與文件。

報告只能說明回答與所給資料之間的關係。原文本身可能有誤，模型也會漏掉同義改寫、跨句資訊和否定關係。重要結論仍需人工核對。

[MIT 授權](LICENSE) · [第三方聲明](THIRD_PARTY.md) · [更新紀錄](CHANGELOG.md)
