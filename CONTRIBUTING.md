# Maintaining R550 · 维护指南

[Start here](README.md) · [中文主页](README.zh-CN.md) · [Public boundary](PRIVACY.md)

## Scope · 范围

Maintain the runtime, typed ports, lifecycle rules, replay compatibility, synthetic demonstrations and documentation together. Keep integration-specific behavior outside this package.

持续维护公开运行时、接口契约、状态机、回放兼容性、合成演示与文档。具体集成逻辑由调用方维护。

## Local checks · 本地验收

Run these commands from the repository root with Python 3.11 or later.

```sh
python -m unittest discover -s tests -v
python -m tools.examples
python -m examples.handoff
python -m examples.review
python -m r550_acquisition verify examples/pause.jsonl
```

The first command runs the test suite. The next compares both generated assets without writing. The handoff example should finish with two shapes in one album and one in the other. The review example should report agreement. The last command independently verifies the committed example.

第一条命令运行测试，第二条逐字节比对两份生成文件且不写盘。交接示例结束时，两个接收端分别保留两个和一个合成图形。索引复核示例应输出一致。最后一条命令独立校验仓库中的记录。

## Change checklist · 修改清单

1. Demonstrate the behavior with a small synthetic test. Include the negative path and the state after failure.
2. Keep admission, data transfer and observation separate. Update the state graph and both README files when a contract changes.
3. Run `python -m tools.examples --refresh` only when intentionally regenerating `examples/pause.jsonl` and `docs/assets/runs.js`. Inspect the changes and rerun the checks.
4. Open `docs/lab.html` locally. Test both languages, each terminal state, pause and resume, and a narrow viewport. The lab must work offline.
5. Review the staged tree against [PRIVACY.md](PRIVACY.md). Include the problem, expected behavior, actual behavior and verification commands in the proposed change.

先用纯合成测试说明正向、异常和失败后状态。保持准入、交接和观察职责独立。接口变更应同步更新状态图和双语主页。仅在确需更新示例时运行带 `--refresh` 的命令，它会覆盖上述两份生成文件。检查差异并重新验收。在本地浏览器验证双语切换、各终态、暂停恢复和窄屏布局。提交前按隐私边界检查全部待提交内容，并附上问题、预期、实际行为和验证命令。

## Compatibility and distribution · 兼容与分发

The Python import is `r550_acquisition`. The optional console entry point is `r550`. Install a local checkout with `python -m pip install .` in an isolated build environment with the declared build requirements available. Running from source needs no installation.

Keep existing trace semantics stable. A change that alters the meaning of a record requires a new schema name, independent fixtures and explicit compatibility tests. Release artifacts should contain only the package and its declared metadata. Test an installed wheel from outside the checkout to detect accidental source imports.

源码可以直接运行。需要安装时，在已具备声明构建依赖的隔离环境执行 `python -m pip install .`。Python 导入名为 `r550_acquisition`，安装后的命令为 `r550`。事件语义若发生变化，应另设格式版本，添加独立样例和兼容测试。发布包仅包含运行库和声明的元数据，安装验证应在源码树外完成，避免误导入源码。

Submit only material you have the right to share under the [MIT License](LICENSE). Keep third-party implementations and data out of the public examples.

只提交有权按 [MIT 许可](LICENSE) 共享的内容。公开示例不引入第三方实现或数据。
