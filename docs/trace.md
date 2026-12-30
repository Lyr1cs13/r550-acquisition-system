# Event trace · 事件记录

[Architecture](architecture.md) · [Canonical fixture](../examples/pause.jsonl) · [Codec](../r550_acquisition/trace.py)

A trace describes a single closed session. Every line is a canonical ASCII JSON object followed by a single LF byte, including the final line. Keys are sorted, with no whitespace outside strings. UTF-8 readers can consume the same bytes.

一份记录只描述一个已关闭的会话。各行均为 ASCII JSON 对象，键按字典序排列，字符串外不加空格。每行都以一个 LF 字节结束，包括最后一行。可以按 UTF-8 读取。

## Schema `r550.events/1`

| Line | Required fields | Rule |
| --- | --- | --- |
| Header | `schema` | Literal schema name. |
| Event | `event`, `seq` | Enumerated event, consecutive integer from 1. |
| Footer | `count`, `sha256` | Number of events and lowercase SHA-256 of the header and all event lines, including LF. |

The first event is `start`. A session ends with exactly one of `end`, `fail` or `cancel`. The [state graph](architecture.md) defines intermediate transitions. The footer is outside the digest. No records may follow it. The verifier reads at most 256 bytes per line and rejects unsupported schemas, malformed or duplicate fields, alternate encodings, incorrect order, truncation and trailing bytes.

首事件为 `start`，末事件为 `end`、`fail`、`cancel` 之一。中间转换见[状态图](architecture.md)。结尾的摘要覆盖文件头和所有事件行，包含换行符，不含结尾行自身。校验器每行最多读取 256 字节，拒绝未知版本、缺失或重复字段、替代编码、顺序错误、截断与尾随内容。

![The synthetic pause fixture rendered as transitions and item counts](assets/pause.svg)

## Inspect the first pause · 检查首次暂停

```python
from r550_acquisition import Event, Phase, project
from r550_acquisition.synthetic import demo

events = demo("pause").events
at_pause = events.index(Event.UNCERTAIN) + 1
before = project(events[:at_pause - 1])
paused = project(events[:at_pause])
resumed = project(events[:at_pause + 1])

assert paused.phase is Phase.PAUSED
assert resumed.phase is Phase.ACTIVE
assert before.items == paused.items == resumed.items
```

`items = accepted + missing + rejected`. Every decision counts once. Lifecycle changes do not increment this total. A failed handoff adds no disposition because the receiver’s final decision is unknown.

各类处理决定分别计数，每次只计一项。状态转换不增加输入总数。交接失败时接收结果未知，不计入任何一类。

## Interpretation · 解释范围

A digest can detect accidental changes. It does not authenticate a sender or validate the underlying work. An exporter with access to a trace can build a new valid file. Verification establishes internal consistency only. Event sequences can expose activity patterns even without original payloads. Follow the [synthetic-only publication policy](../PRIVACY.md).

摘要能帮助发现意外改动，无法认证来源或证明实际工作质量。任何能重新生成文件的一方都可以产生新的有效摘要。校验通过只说明记录内部一致。事件顺序即使不含原始输入也可能暴露活动规律，公开时只允许[纯合成示例](../PRIVACY.md)。
