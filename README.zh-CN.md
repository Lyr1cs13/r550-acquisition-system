<p align="center">
  <img src="docs/assets/overview.svg" alt="R550 采集系统。Python 3.11 及以上，标准库运行，MIT 许可。" width="100%">
</p>

<p align="center">
  <a href="README.md">English</a>　·　<b>简体中文</b>　·　<a href="#快速开始">快速开始</a>　·　<a href="#逐步回放">逐步回放</a>　·　<a href="docs/system-design.md">系统设计</a>　·　<a href="docs/architecture.md">运行时</a>　·　<a href="docs/trace.md">记录格式</a>　·　<a href="PRIVACY.md">隐私边界</a>
</p>

R550 采集系统把资源检查、会话调度、数据交接和记录复核分开。设备适配器负责读写，运行时负责决定何时允许读取。公开示例使用合成输入，可在本地复现状态变化。

[系统架构](docs/system-design.md)介绍各模块的职责。下面用一次暂停和恢复说明 `Gate` 如何控制 `Source.read()`。

## 快速开始

使用 Python 3.11 或更高版本，在仓库根目录运行。以下命令只依赖标准库，可全程离线执行。

```sh
python -m r550_acquisition demo --case pause
python -m r550_acquisition verify examples/pause.jsonl
```

第一条命令运行示例并在内存中复核回放，第二条命令读取[随仓库提供的合成记录](examples/pause.jsonl)。两者应输出相同的摘要。

```json
{"accepted": 1, "events": 7, "last": "end", "missing": 1, "phase": "complete", "rejected": 1}
```

![七个事件中，第 3 步暂停，第 4 步恢复。这两步都没有消耗新的输入。](docs/assets/pause.svg)

**图 1　暂停和恢复期间的输入计数。** 第 2 步接收一项。第 3 步就绪条件变为未知，会话释放独占权。第 4 步重新检查后恢复。计数始终为 1，直到第 5 步才发生下一次读取。[会话测试](tests/test_session.py)还核对了暂停时的读取调用次数。

## 逐步回放

下载仓库后，在本地浏览器中打开 [`docs/lab.html`](docs/lab.html)，点击“中文”。页面可离线使用，无须启动服务。选择任意事件，即可对照状态变化、分类计数和对应的 JSON 行。四组示例由上面的 Python 实现直接生成。

| 情形 | 命令 | 观察重点 |
| --- | --- | --- |
| 正常结束 | `python -m r550_acquisition demo` | 接收、缺失和拒绝分别计数。 |
| 暂停恢复 | `python -m r550_acquisition demo --case pause` | 第 3 步释放使用权，第 4 步重新核验，两步的输入计数都没有改变。 |
| 接收端异常 | `python -m r550_acquisition demo --case fault` | 失败后不自动重试结果不明的交接。 |
| 主动取消 | `python -m r550_acquisition demo --case cancel` | 调用方可以提前结束会话并释放使用权。 |

也可以保存记录后再回放。写入时请选择尚不存在的文件名，程序会拒绝覆盖已有文件。

```sh
python -m r550_acquisition demo --case fault --out fault.jsonl
python -m r550_acquisition verify fault.jsonl
```

这份故障示例可以通过记录校验，同时摘要显示 `"phase": "failed"`。退出码反映记录是否完整、合法，阶段字段说明这次会话怎样结束。

## 整体架构

![绿色为可运行实现，蓝色为类型化接口，紫色虚线为仅描述职责的系统组件。](docs/assets/system.svg)

**图 2　系统分工。** 绿色组件可直接运行，包括资源健康汇总、本地互斥、受控交接、事件回放与索引比对。蓝色组件给出接口契约。紫色虚线组件描述集成方的职责。设备实现、调度策略、持久化存储和运维恢复均留在公开树外。

运行 `python -m examples.review`。接收端用合成输入建立内存索引，复核端读取已结束会话的事件记录，逐类比较索引和事件中的计数。预期输出为 `agrees`。失败的会话也可能与索引完全相符，因此这个结果只代表账目一致。

### 会话接口

![就绪检查和独占权共同决定能否进入会话。接收端保留输入，公开事件只承载处理决定。在线运行和离线回放使用相同的状态转换函数。](docs/assets/contracts.svg)

**图 3　一次读取的调用顺序。** 实线表示调用和数据流。虚线表示接收端的处理决定，以及复核时送回状态转换函数的事件。

| 职责 | 接口约定 | 实现 |
| --- | --- | --- |
| 准入与互斥 | 共用一个 `Lease` 的会话互斥。启动、恢复、每次读取前都检查 `Gate`。 | [会话调度](r550_acquisition/runtime.py) |
| 数据交接 | `Source[T]` 返回输入或正常结束，`Receiver[T]` 负责处理输入并返回分类。 | [类型化接口](r550_acquisition/ports.py) |
| 运行状态 | 不可变快照给出阶段、最近事件和各类计数。 | [状态模型](r550_acquisition/model.py) |
| 离线复核 | 校验格式、顺序、状态转换和结尾摘要。 | [编解码器](r550_acquisition/trace.py) |
| 健康与复核 | 任一必要条件未知时不放行。独立核对索引，分别报告一致、不一致和未知。 | [系统边界](r550_acquisition/system.py) |
| 可复现示例 | 实时运行和离线复算使用同一个状态转换函数。 | [合成输入](r550_acquisition/synthetic.py) |

### 会话状态

<picture>
  <source media="(max-width: 640px)" srcset="docs/assets/lifecycle-mobile.svg">
  <img src="docs/assets/lifecycle.svg" width="100%" alt="只有活动状态允许读取，活动和暂停状态都允许取消。">
</picture>

**图 4　会话状态转换。** 就绪检查受阻或结果未知时，会话进入暂停状态。恢复前要重新检查并取得使用权。正常结束与失败只会从活动状态发生，取消则可在活动或暂停时执行。离线回放也使用这份[状态转换表](r550_acquisition/model.py)。

### 作为库使用

```python
from r550_acquisition import Lease, Phase, Session, project
from r550_acquisition.synthetic import Classifier, Switch, Symbol, Symbols

source = Symbols(Symbol.CIRCLE, Symbol.EMPTY)
with Session(Switch(), source, Classifier(), Lease()) as session:
    while session.state.phase is Phase.ACTIVE:
        session.step()

assert session.state == project(session.events)
assert session.state.phase is Phase.COMPLETE
assert session.state.accepted == session.state.missing == 1
```

运行 `python -m examples.handoff` 可以查看[自定义输入端和接收端](examples/handoff.py)。两个独立会话轮流取得使用权，彼此的输入保留在各自的接收端。

## 验证范围

```sh
python -m unittest discover -s tests -v
python -m tools.examples
```

测试覆盖使用权竞争、回调重入、暂停恢复、异常收尾、隐私边界、确定性回放、损坏记录和命令行行为。第二条命令重新生成示例，并逐字节核对离线页面的数据和示例文件。

- **运行边界**　同一会话的操作由调用方串行执行。共享使用权只在一个进程内生效。适配器负责阻塞处理、持久化和故障恢复。
- **数据边界**　公开记录不写入原始输入、标签、自由文本或时间戳。事件顺序和计数仍可能暴露活动信息，只发布纯合成示例。
- **验证边界**　摘要用于发现意外改动，无法证明来源。测试仅覆盖公开接口和合成适配器，未涉及硬件集成或部署验收。

继续阅读 [架构与异常行为](docs/architecture.md)、[记录格式](docs/trace.md)、[隐私边界](PRIVACY.md) 和 [维护指南](CONTRIBUTING.md)。

[MIT 许可](LICENSE) · 标准库运行 · 可离线使用
