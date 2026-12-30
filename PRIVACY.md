# Privacy boundary · 公开边界

**This repository is for reusable interfaces and synthetic examples.** Every published event trace must be reproducible from symbolic inputs in the repository.

**本仓库仅维护可复用接口与合成示例。** 每份公开记录都应能从仓库内的符号输入独立生成。

| Publish · 可公开 | Keep separate · 不进入公开树 |
| --- | --- |
| Typed ports, lifecycle rules, independent tests | Deployment-specific adapters and operating procedures |
| Synthetic symbols and generated fixtures | Observations, measurements, routes and operational histories |
| Abstract diagrams and interface documentation | Maps, media, calibration values and local settings |
| Minimal issue reproductions built from the public API | Identifiers, connection details, local paths, credentials and raw logs |

## What crosses the boundary

- One item exists in the caller’s source and receiver and passes through the session during a step. The session retains only the typed outcome. The adapters remain under the caller’s control.
- The trace contains a schema name, event names, sequence numbers, a count and a checksum. It has no extension field for arbitrary text. The count and order themselves may be sensitive.
- The lab loads fixed local assets and accepts no uploads. It never needs a server. Adapter exception texts are excluded from event records.
- A trace from outside the example generator stays private. Renaming its fields or stripping a label does not make its history synthetic.

## 数据流向

输入由调用方的输入端和接收端管理，执行一步时经过会话。会话只保留类型化的处理决定，适配器仍由调用方控制。事件文件只允许版本、事件名、序号、计数和校验摘要，不接受附加自由文本。事件数量和顺序本身也可能敏感。

离线演示只加载仓库内固定文件，不接收上传，无须联网。适配器异常文本不会出现在事件记录中。示例生成器以外的记录一律保留在公开树外，删除标签或改名不能将真实记录转化为合成示例。

## Before sharing · 提交前

Reproduce the issue with a clean symbolic input. Inspect every staged file, including generated assets and filenames. If a behavior cannot be explained without private material, keep it outside the public issue tracker and public history.

仅用重新构造的符号输入复现问题。逐项检查待提交文件、生成资源和文件名。依赖私有材料才能解释的内容不应进入公开讨论或提交历史。
