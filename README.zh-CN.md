# <img src="claimpier/web/mark.svg" width="35" alt=""> ClaimPier

**逐句检查 AI 回答，找出它到底引用了哪段原文。**

[English](README.md) · [繁體中文](README.zh-TW.md) · [判断方法](docs/METHOD.md) · [接口说明](docs/API.md) · [评测与局限](docs/EVALUATION.md) · [参与开发](CONTRIBUTING.md)

知识库问答里有一种很容易漏看的错误。AI 说对了内容，却把引用标到了另一份资料上。在[内置示例](examples/tidedb.zh.json)里，它引用价格表来说明开源许可证。ClaimPier 会把价格表和真正写明许可证的第 3 份资料放在一起，供你核对。

![报告中圈出 AI 写的 8000 次和原文里的 5000 次，并单独标出引用错位](docs/images/audit-zh.png)

## 先试一次

**Windows x64** 用户拿到便携版 ZIP 后，完整解压并双击 `Start-ClaimPier.cmd`。压缩包包含默认模型和运行环境。[便携版说明](docs/WINDOWS.md)

**从源码运行**时，在仓库根目录打开终端，使用 Python 3.10 或更高版本。建议先激活虚拟环境。

```sh
python -m pip install .
python -m claimpier fetch
python -m claimpier serve --open
```

首次下载约 355 MB 模型及分词器并检查文件完整性。之后可以断网运行，用 CPU 推理，无需 API 密钥。服务只监听本机，默认地址为 `http://127.0.0.1:8765/?lang=zh`。按 Ctrl+C 停止。

如果只想看看界面，可以在仓库根目录运行 `python -m claimpier serve --model rules --open`。这种模式无需安装依赖或下载模型，只做文字匹配和部分数值、频率检查。

## 建议先看这三句

1. 点开第 2 句。AI 写每月可以查询 **8000** 次，原文写的是 **5000** 次。点「定位原文」核对上下文。
2. 点开第 3 句。许可证条款在资料 3，回答却引用资料 2。选择「应用并核查」后，只有引用编号会变，也可以撤销。
3. 点开第 4 句。资料中没有说明是否提供全天候电话支持，因此需要补证据。

<details>
<summary>展开查看引用修正和模型分数</summary>

<img src="docs/images/citation-zh.png" alt="建议把许可证的引用从资料 2 改成资料 3，两个出处并列显示" width="680">

</details>

## 检查自己的回答

在核查台点「新建」，粘贴回答，再添加参考资料。也可以导入 TXT、Markdown 或整组 JSON。来源编号可用 `[1]`、`[A, B]` 或 `【1】`。输入内容只发给本机服务，应用不会保存输入历史。导出文件包含原文片段，请妥善保管。

每一句有两个独立结果。**证据判断**区分有据支持、与原文矛盾、证据不足和资料分歧。**引用判断**检查标注的来源是否对应，另列出缺少引用、引用错位、编号不存在和部分引用无据等问题。

## 接入 Python 或持续集成

```python
from claimpier import Auditor

auditor = Auditor()
report = auditor.audit({
    "answer": "地图可以导出 [2]。",
    "sources": [
        {"id": "1", "title": "手册", "text": "地图可以导出。"},
        {"id": "2", "title": "价格表", "text": "试用期为 30 天。"},
    ],
})
row = report["claims"][0]
print(row["verdict"], row["attribution"], row["suggestion"])
# supported misattributed 1
```

```sh
claimpier audit examples/tidedb.zh.json --format markdown
claimpier batch examples/batch.jsonl --strict > reports.jsonl
```

启用 `--strict` 后，全部通过返回 `0`，有待复核项返回 `1`，输入或运行出错返回 `2`。内置样例特意包含错误，所以第二条命令会返回 `1`。详见 [JSON 格式和本地 HTTP 接口](docs/API.md)。

## 结果能信到什么程度

程序先用 BM25 找出相关段落，再用[多语言 mDeBERTa](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli)做自然语言推断，最后检查数字和关键用词。每个结果都能查看来源编号、原文、字符位置和判断依据。

在项目手写的 72 组中英文句对中，默认配置有 55 组符合预期。在 8 个多资料场景的 25 句话中，有 22 句同时判对了证据关系和引用关系。另有 [6 个繁体中文场景](benchmarks/rag.zh-TW.jsonl)，24 句中有 22 句同时判对。样本很小，也参与过开发调试，不能代表真实业务准确率。详见[评测记录及失败案例](docs/EVALUATION.md)。

报告只能说明回答和所给资料的关系。原文本身可能不准确，模型也会漏掉同义改写、跨句信息和否定关系。请人工复核重要结论。

[MIT 许可证](LICENSE) · [第三方说明](THIRD_PARTY.md) · [更新记录](CHANGELOG.md)
