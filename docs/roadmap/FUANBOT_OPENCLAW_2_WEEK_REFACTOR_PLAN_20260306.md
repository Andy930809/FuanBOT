# FuanBOT 对标 OpenClaw 的 2 周重构清单（2026-03-07 至 2026-03-20）

最后更新：2026-03-06

## 1. 目标

在不扩张产品边界的前提下，把 `FuanBOT` 从“可运行的 Discord-first Agent”推进到“结构更稳定的 OpenClaw-lite”。

两周内只做四类事：

1. 收敛运行时装配。
2. 补齐 Subagent 闭环。
3. 引入最小路由抽象。
4. 冻结存储与诊断策略。

## 2. 非目标

以下内容明确不进入这 2 周范围：

- 不新增渠道。
- 不实现完整插件系统。
- 不做移动端节点、Canvas、Camera、Screen、Location。
- 不做远程网关、Tailscale、复杂多租户。
- 不追求与 `openclaw` 配置或协议完全兼容。

## 3. 预期交付物

- 统一的 runtime/build 装配入口。
- 一套最小路由解析层。
- 一套更完整的 Subagent 生命周期管理。
- 更清晰的存储默认策略与文档。
- 一组覆盖重构主链路的回归测试。

## 4. 优先级

### P0

- 统一装配逻辑，消除重复 runtime 构建。
- 保证 Subagent 与主 Agent 运行时一致。

### P1

- 引入最小路由解析抽象。
- 自动回推 Subagent 结果与状态。

### P2

- 收敛存储策略。
- 强化 `doctor` 与文档同步。

## 5. Week 1（2026-03-07 至 2026-03-13）

### 5.1 任务一：统一 runtime 装配

目标：把 CLI 里重复的对象构建逻辑抽离成单一入口。

建议调整：

- 从 `src/fuanagent/cli/commands.py` 提取统一工厂。
- 新增类似 `src/fuanagent/runtime/factory.py` 或 `src/fuanagent/runtime/app.py` 的模块。
- 把以下对象的创建关系统一收口：
  - `LiteLLMProvider`
  - `AgentLoop`
  - `MessageBus`
  - `ChannelManager`
  - `HeartbeatService`
  - `ControlPlaneService`
  - `WebConsoleService`
  - `CronService`

验收标准：

- `agent` 和 `gateway` 命令不再各自拼装一遍 `AgentLoop(...)`。
- 运行参数只有一处映射逻辑。
- 原有测试全部通过。

### 5.2 任务二：Subagent 运行时一致性

目标：让 Subagent 不再是“简化版 AgentLoop”，而是复用主 runtime 的关键配置。

当前问题：

- `src/fuanagent/agent/subagent.py` 中 `AgentFactory.create()` 只继承了模型和基础推理参数。
- Web、Exec、Storage、Trace 等运行时配置没有完整继承。

建议调整：

- 为 `AgentLoop` 引入可复用的 runtime config 对象，或明确的构造参数模型。
- Subagent 创建时复用主 runtime config，而不是手工挑几个参数复制。
- 为 Subagent 明确超时和取消语义。

验收标准：

- Subagent 和主 Agent 的工具可用性一致。
- `sqlite/web/exec/trace` 等关键能力行为一致。
- 现有 `test_subagent.py` 扩展后通过。

### 5.3 任务三：Subagent 自动回推与状态播报

目标：补上 `Phase 3` 中“可观测 + 可回收结果”的核心缺口。

建议调整：

- Subagent 完成时自动向当前会话推送结构化摘要。
- running 状态按固定周期播报。
- 失败、取消、超时要有统一回报格式。

建议涉及文件：

- `src/fuanagent/agent/subagent.py`
- `src/fuanagent/agent/tools/spawn.py`
- `src/fuanagent/agent/loop.py`
- `src/fuanagent/heartbeat/service.py`

最小输出字段：

- `task_id`
- `session_key`
- `label`
- `status`
- `result_preview` 或 `error`

验收标准：

- 用户在群聊或当前会话里无需再次追问，也能收到任务完成摘要。
- 同会话同标签任务仍可复用 running task。
- follow-up 不会盲目重复 spawn。

## 6. Week 2（2026-03-14 至 2026-03-20）

### 6.1 任务四：引入最小路由抽象

目标：把“渠道消息 -> 会话键 -> Agent 选择”的逻辑显式化，为后续多渠道和多 agent 留出骨架。

建议原则：

- 不一次性照搬 `openclaw` 的复杂路由。
- 只实现当前需要的最小版本。

建议第一版能力：

- 输入：`channel`、`chat_id`、`session_id`、`sender_id`、可选 `guild_id`。
- 输出：`session_key`、`agent_id`、`matched_by`。
- 默认仍只支持单 agent，但接口要留好。

建议新增模块：

- `src/fuanagent/routing/resolve.py`
- `src/fuanagent/routing/types.py`

建议调整文件：

- `src/fuanagent/bus/events.py`
- `src/fuanagent/channels/discord/discord_channel.py`
- `src/fuanagent/control_plane/service.py`

验收标准：

- Session key 生成不再散落在多个入口。
- Discord 与 WS 控制面共用同一套会话解析逻辑。
- 后续新增渠道时不需要重复抄会话拼接规则。

### 6.2 任务五：冻结存储策略

目标：结束“先做两个后端再说”的模糊状态，明确主路径。

建议策略：

- 保留 `jsonl` 兼容读取，不再把它当未来主路径。
- 明确 `sqlite` 为后续默认主路径。
- 在文档中写清楚切换策略和兼容边界。

建议涉及文件：

- `src/fuanagent/config/schema.py`
- `src/fuanagent/session/manager.py`
- `src/fuanagent/agent/memory.py`
- `src/fuanagent/storage/sqlite_store.py`
- `docs/phase/phase2.md`
- `docs/overview/README.md`

验收标准：

- 文档与代码中的默认策略一致。
- `storage-query`、`storage-export` 继续可用。
- 不引入额外迁移复杂度。

### 6.3 任务六：强化 Doctor 与文档同步

目标：让排障能力跟上重构后的真实结构。

建议补充检查项：

- runtime 关键目录是否可写。
- SQLite 路径是否可初始化。
- Web 工具配置是否完整。
- Subagent 配置是否与主 runtime 一致。
- Playwright 相关依赖或策略是否可用。

建议涉及文件：

- `src/fuanagent/doctor.py`
- `docs/overview/README.md`
- `docs/phase/phase3.md`
- 本次归档文档

验收标准：

- `doctor` 对最常见的运行问题能给出明确修复建议。
- 文档不再出现明显漂移。

## 7. 测试清单

两周内至少补齐以下回归：

- runtime factory 装配测试。
- Discord 与 control plane 的统一 session 解析测试。
- Subagent 自动回推测试。
- Subagent follow-up 防重复创建测试。
- Subagent 超时/取消/失败状态测试。
- SQLite 主路径下的会话、记忆、审计联动测试。
- `doctor` 新规则测试。

建议继续使用：

- `.\.venv\Scripts\python.exe -m pytest tests -q`

## 8. 两周结束时的验收标准

两周结束后，`FuanBOT` 至少应达到以下状态：

- CLI 与 Gateway 共用统一 runtime 构建逻辑。
- Subagent 能自动回推结果，并具备基本状态播报。
- Session 与 route 解析有统一入口。
- 存储默认策略明确，文档与代码一致。
- 回归测试稳定通过。

## 9. 两周后再考虑的事项

以下事项建议延后到本轮重构完成后再评估：

- 新渠道接入。
- 完整插件系统。
- 更复杂的权限系统。
- 更丰富的控制台交互能力。
- 节点能力与远程网关能力。

## 10. 一句话原则

这 2 周不是继续“长功能”，而是把现有能力压实成更稳定的骨架：

> 先把 `FuanBOT` 做成结构稳定的 `OpenClaw-lite`，再决定要不要扩到更大的平台面。
