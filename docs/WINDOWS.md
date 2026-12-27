# ClaimPier for Windows x64

## 繁體中文

1. 將整個 ZIP 解壓縮到較短的路徑，例如 `D:\Apps`，並保留原本的資料夾結構。
2. 按兩下 `Start-ClaimPier.cmd`。程式會在本機驗證及載入模型，再開啟瀏覽器。若沒有自動開啟，請複製終端機顯示的網址。可在工作台右上角切換為繁體中文。
3. 先展開範例的第 2 句，比對回答中的 8000 與原文中的 5000。再看第 3 句的引用建議，試著按「套用並查核」。
4. 按「新增」即可貼上自己的回答及參考資料。引用編號的格式為 `[1]`。若要保留結果，請先匯出。報告包含原文片段，請妥善保存。
5. 使用完畢後，在終端機按 Ctrl+C 停止服務。

本版已包含 Python 和預設模型，可離線使用，無需 API 金鑰。遇到 DLL 載入錯誤時，請查看 [ONNX Runtime 的 Visual C++ 執行階段需求](https://onnxruntime.ai/docs/install/)。請在可信任的裝置上使用。

## 简体中文

1. 把完整压缩包解压到一个短路径，例如 `D:\Apps`。请保留文件夹结构。
2. 双击 `Start-ClaimPier.cmd`。首次加载会校验模型文件。浏览器会自动打开本机页面，终端也会显示地址。
3. 先看内置的虚构示例，再点「新建」粘贴自己的 AI 回答和参考资料。引用编号形如 `[1]`。
4. 用完按 Ctrl+C 停止服务。关闭前导出需要保留的内容。工具不维护输入历史，导出的报告会包含原文摘录。

运行包内含默认模型和 Python 环境，无需 API 密钥。若出现加载 DLL 的错误，请检查是否具备 [ONNX Runtime 要求的 Visual C++ 运行库](https://onnxruntime.ai/docs/install/)。只在可信设备上使用。

## English

Extract the entire ZIP to a short local path. Double-click `Start-ClaimPier.cmd` and leave the console open. The browser opens a loopback address on a free port. Stop the server with Ctrl+C. The default model is included. No Python installation or API key is required.

If a DLL fails to load, check the [Microsoft Visual C++ runtime requirement](https://onnxruntime.ai/docs/install/). Use on a trusted device. Reports can contain source excerpts. Export anything you want to keep before closing.

## CLI

Run these commands in PowerShell from the extracted folder.

```powershell
.\claimpier.cmd verify
.\claimpier.cmd audit .\examples\tidedb.zh.json --format markdown
.\claimpier.cmd batch .\examples\batch.jsonl --strict
```

The examples deliberately include errors, so the final command should return exit code 1.

## Runtime

`runtime\python.exe` runs with an isolated module path. The application sources live in `runtime\packages\claimpier`. See `THIRD_PARTY.md` for licenses and upstream links.
