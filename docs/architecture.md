# Architecture · 系统架构

[System map · 系统导览](system-design.md) · [English overview](../README.md) · [中文主页](../README.zh-CN.md) · [Trace format](trace.md)

## Responsibilities · 职责

![Public port and event architecture](assets/contracts.svg)

The public model has two integration surfaces. An application supplies a gate, a source, a receiver and a shared lease. A status reader consumes immutable summaries or verified traces. The runtime never needs a serializer for the application’s payload type.

应用侧提供就绪检查、输入端、接收端与共享使用权。观察侧只读取不可变快照或已经校验的记录。运行时无须知道如何序列化应用的输入类型。

| Port | Contract | 实现约束 |
| --- | --- | --- |
| `Gate.check()` | Returns a typed `Readiness` decision. | 缺失、异常或类型不符均按未知处理。 |
| `combine(*checks)` | A known block wins. All checks must explicitly report ready. An empty group is unknown. | 已知阻断优先，空集合无法授权。 |
| `Lease` | Share one instance across competing sessions. An unrelated instance grants independent access. | 同一资源的竞争者必须使用同一个实例。 |
| `Source[T].read()` | Produces one item. Only `None` means end of input. | 缺失项必须显式表示，不能与正常结束混用。 |
| `Receiver[T].commit(item)` | Returns one typed disposition after the application handles the item. | 接收端自行决定如何保存输入，含义不明的失败必须中止。 |
| `Session.state` | A frozen projection. Each event creates a new snapshot. | 已取得的快照不会随运行改变。 |
| `Session.events` | An immutable tuple of event types in order. | 只记录动作及处理结果，不附原始输入。 |

## Lifecycle · 生命周期

```mermaid
stateDiagram-v2
    [*] --> New
    New --> Active: start
    Active --> Active: accept / reject / gap
    Active --> Paused: pause / block / uncertain
    Paused --> Active: resume
    Active --> Complete: end
    Active --> Failed: fail
    Active --> Cancelled: cancel
    Paused --> Cancelled: cancel
    Complete --> [*]
    Cancelled --> [*]
    Failed --> [*]
```

**Admission.** Start and resume claim a shared lease, then call the gate. If either condition fails, the operation raises `Unavailable` and the prior state remains intact. Failed admission leaves no event because no session transition occurred. A successful resume always checks again.

**准入。** 启动和恢复先争取使用权，再检查就绪状态。任一条件不满足时，操作抛出 `Unavailable`，保留原状态。准入未发生转换，因此也不写入事件。每次恢复均重新核验。

**Handoff.** Each step rechecks readiness before reading. A block or an uncertain result pauses the session and releases its lease. An item passes directly to the receiver. An exception in a data adapter, or a malformed disposition, ends the session with `fail`. The receiver may already have produced a side effect. Reconcile that outcome in the application before retrying any work.

**交接。** 每次读取前都会复核就绪条件，已阻断或未知都将暂停会话并释放使用权。输入直接传给接收端。数据适配器抛出异常或返回无效分类时，会话以 `fail` 结束。接收端可能已经产生了副作用，再次尝试前应由应用核对实际结果。

**Observation.** `advance` defines legal edges. The live supervisor calls it once per event. `project` applies it to a typed event sequence, including incomplete prefixes. `verify` applies it to a complete serialized trace while checking the byte format. These routes must agree on a closed session.

**观察。** `advance` 统一定义合法转换。运行时逐事件更新快照，`project` 可复算任意合法前缀，`verify` 只接受已关闭的序列化记录并核对字节格式。同一已结束会话的三条路径必须给出相同结果。

## Operating limits · 运行边界

- Serialize operations on each session. Distinct sessions may compete for a common in-process lease. There is no distributed lock, fairness guarantee or automatic takeover.
- Gate checks apply at call boundaries. Adapters own deadlines, cancellation of a blocking call and resource cleanup. The supervisor cannot interrupt a call already in progress.
- An in-memory session retains one event per transition. Replay reads one bounded record at a time. The API provides no transactional recovery for a process crash.
- Leaving a context early cancels an active or paused session. A closed session cannot reopen. Replay does not invoke an adapter.

同一会话需串行调用。使用权只在进程内生效，不保证排队公平，也不自动接管。运行时只在调用边界检查状态，无法中断适配器内部的阻塞操作。适配器负责超时、取消和资源释放。会话按转换次数保留事件，离线复核逐行读取，不提供进程崩溃后的事务恢复。提前离开上下文会取消活动或暂停的会话。已结束的会话不能重开，离线复核不会调用适配器。

[Custom adapter example](../examples/handoff.py) · [State tests](../tests/test_session.py) · [Privacy boundary](../PRIVACY.md)
