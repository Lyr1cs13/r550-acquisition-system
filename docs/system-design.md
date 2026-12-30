# System design · 采集系统设计导览

[English home](../README.md) · [中文主页](../README.zh-CN.md) · [Session lifecycle](architecture.md) · [Event format](trace.md)

The system separates permission to act, ownership of data and evidence for later review. This map describes responsibilities. Its boxes represent software roles and carry no information about physical topology, quantities or deployment policy.

系统把行动授权、数据归属和事后复核分开。下图按职责描述协作关系，方框对应软件角色。组件的数量、连接方式和实际运行策略均由集成侧决定。

![System map. Green is runnable code, blue is a typed port and dashed purple is a design boundary.](assets/system.svg)

| Legend | Public scope | 公开范围 |
| --- | --- | --- |
| **CORE** | Runnable Python behavior with synthetic tests | 有可执行实现和纯合成验证 |
| **PORT** | Typed contract to be supplied by the caller | 接口与数据语义，实际适配器由调用方提供 |
| **DESIGN** | Architectural responsibility and failure boundaries | 仅说明职责和失效边界，不包含现场实现 |

## Control plane · 控制面

**Intent and scheduling.** A caller requests work, pause, resume or cancellation. A coordinator owns ordering, resource conflicts and admission policy. It keeps pending intent separate from confirmed ownership. A queued request, an old status snapshot or a recovered connection cannot by itself restart a session.

**意图与调度。** 上层提出工作、暂停、恢复或取消请求。协调器负责排序、资源冲突和准入策略，区分等待处理的意图与已确认的使用权。排队请求、旧状态快照和连接恢复都不能单独触发重新执行。

**Admission and health.** The public [supervisor](../r550_acquisition/runtime.py) implements one owner per shared in-process lease. [HealthGate](../r550_acquisition/system.py) combines independent resource probes. Each adapter decides whether its own evidence is fresh. Missing or invalid evidence becomes unknown. A known block still wins if another probe fails. The supervisor releases its lease when readiness drops and requires explicit re-entry.

**准入与健康。** 公开版使用进程内共享使用权维持互斥，由 HealthGate 汇总独立的资源检查。各适配器自行判断证据是否新鲜。证据缺失或类型不符按未知处理。一个检查异常时，其他检查给出的明确阻断仍然有效。运行中失去就绪条件会暂停并释放使用权，恢复必须再次申请。

**Integration boundary.** Discovery, identity binding, inter-process fencing, timeouts, preemption, conflict resolution and the scheduling algorithm belong to the integration. A shared Python lease cannot enforce ownership across process boundaries. A gate cannot revoke an already executing adapter call.

**集成边界。** 资源发现、身份绑定、跨进程互斥、超时、抢占、冲突处理与具体调度算法不在公开实现内。进程内使用权无法跨进程授权。就绪检查也无法撤销已进入适配器的调用。

## Data plane · 数据面

| Responsibility | Public module | Integration responsibility |
| --- | --- | --- |
| Device adaptation | [Gate and Source](../r550_acquisition/ports.py) | Own connections, readiness evidence, transport and input validation. |
| Handoff | [Session.step](../r550_acquisition/runtime.py) | Bound blocking calls and define cleanup during interruption. |
| Persistence | [Receiver](../r550_acquisition/ports.py) | Own payloads, durable writes and acknowledgement semantics. |
| Catalog | [IndexView](../r550_acquisition/system.py) | Select a consistent closed scope and expose only aggregate decisions. |
| Review | [verify](../r550_acquisition/trace.py) and [compare_index](../r550_acquisition/system.py) | Check provenance, completeness, suitability and publication rights separately. |

设备适配层负责连接、资源健康与输入校验。运行层只处理有类型的输入与处理结果，接收端负责数据归属、持久化和确认语义。索引视图只提供同一已关闭范围内的分类汇总。数据质量、来源、完整性和发布权限仍需独立复核。

The storage service owns the relationship between original content, index entries and derived views. A committed disposition should be returned only after the adapter’s promised write boundary has been reached. If the outcome of a write is unknown, stop and reconcile it before retrying. Rebuilding a derived view must never mutate the original content.

存储层维护原始内容、索引项和派生视图之间的关联。适配器达到约定的写入完成条件后才能确认结果。写入结果不明时先停止，核对后再决定是否重试。重建派生视图不应回写原始内容。

## Evidence and quality · 证据与质量复核

Use the [independent index example](../examples/review.py) to exercise the public seam.

```sh
python -m examples.review
```

The receiver builds a symbolic in-memory index. A second path replays the session’s canonical event bytes. The comparison prints `agrees` when accepted, rejected and missing totals agree category by category. Both paths share an input, so this checks accounting consistency only. No raw item is read by the reviewer.

接收端用合成符号建立内存索引，另一条路径独立回放会话事件。两侧接收、拒绝和缺失计数逐项相同时输出 `agrees`。两条路径源于同一批输入，因此只能证明账目一致。复核端不读取原始输入。

| Question | Evidence | Interpretation |
| --- | --- | --- |
| Did the session finish normally? | Terminal phase | A closed trace may describe cancellation or failure. |
| Is the trace internally valid? | Canonical bytes, order, transitions, digest | A passing check does not establish authenticity. |
| Does the index agree? | Independent totals for the same closed scope | `mismatch` demands reconciliation. `unknown` preserves uncertainty. |
| Are the outputs usable? | Application-specific quality review | This decision belongs to the owner of the data. |

会话正常结束、记录校验通过、索引相符和输出可用是独立判断。已失败的会话也可能与索引完全一致。索引缺失或无法读取应记为未知，不能按零项处理。计数一致也无法发现等量替换、内容错误或来源错误。

## Operations and isolation · 运维与失效隔离

| Incident | Containment | Recovery owner |
| --- | --- | --- |
| Admission refused or resource busy | Leave the pending request unconsumed. | Caller re-evaluates intent. |
| Probe unavailable during work | Pause before the next read and release ownership. | Coordinator requests a fresh admission. |
| Source or receiver throws | Record a bounded failure event and release the lease. | Adapter owner reconciles possible side effects. |
| Index unavailable | Preserve original observations and report unknown. | Storage owner rebuilds a derived view independently. |
| Trace damaged | Refuse replay and preserve the original artifact. | Reviewer selects a trusted copy. |
| Status reader disconnected | Status becomes unknown. No control request follows. | Observer refreshes its view. |

观察与控制分别授权。面板或读者失联时只能将观察标记为未知，不能推断资源离线，也不能替代控制者发出动作。存储失联不能把缺失伪装成零。记录损坏时应拒绝回放并保留原件。数据交接异常后不自动补发，先由适配器拥有方核实副作用。

A deployment owner supervises startup, version compatibility, health after change, rollback and recovery of privileged services. Observer changes should be independently reversible. The public runtime supplies immutable status and deterministic validation. It contains no provisioning tools, service manager, production policies or recovery credentials.

部署方负责启动互锁、版本兼容、变更后健康检查、回退及受控服务恢复。观察侧变更应能单独回退。公开运行库提供不可变状态和确定性验证，未包含设备部署工具、服务管理器、生产策略或任何接入信息。

## Find the evidence · 验证入口

- [Health composition, index isolation and reconciliation](../tests/test_system.py)
- [Lease ownership, lifecycle and cleanup](../tests/test_session.py)
- [Malformed records, replay and CLI behavior](../tests/test_trace.py)
- [Maintenance and compatibility](../CONTRIBUTING.md) · [Publication boundary](../PRIVACY.md)
