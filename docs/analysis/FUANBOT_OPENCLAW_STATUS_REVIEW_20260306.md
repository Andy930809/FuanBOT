# FuanBOT 现状评估与 OpenClaw 对标结论（2026-03-06）

最后更新：2026-03-06

## 1. 结论摘要

- `FuanBOT` 当前不是偏题项目，而是一个已经完成大半个 `Phase 2`、正在进入 `Phase 3` 的 `OpenClaw-lite`。
- 当前主线方向总体正确：`Discord + Agent Loop + Tool Runtime + Session + Control Plane + Storage + Doctor` 这条链路已经建立。
- 真正的差距不在“有没有更多功能”，而在“有没有平台化基础设施”。`openclaw` 的完整度主要来自：统一路由、插件系统、多渠道抽象、节点能力、配置迁移与长期运维体系。
- 如果继续开发 `FuanBOT`，短期最该补的是运行时一致性、路由抽象、Subagent 闭环和存储策略收敛，而不是继续扩功能面。

## 2. 当前进展判断

### 2.1 已完成部分

- Agent 主循环与工具调用已经是实装能力，不是演示壳。
- Discord 渠道已经支持消息接入和多会话命令。
- WS 控制平面 v1 已落地，支持最小远程运行和状态订阅。
- 只读 Web 控制台已落地，可查看状态和最近错误。
- `doctor` 已具备基础诊断能力。
- 存储已经支持 `jsonl/sqlite` 双后端，且 SQLite 已覆盖会话、记忆、`exec` 审计。

### 2.2 阶段判断

- `Phase 1`：已完成。
- `Phase 2`：核心目标基本完成，剩余主要是文档、升级说明、浏览器自动化闭环补测。
- `Phase 3`：已开头，但只完成了最基础的一层，距离“稳定性与平台化闭环”还有明显差距。

## 3. 已经做对的方向

### 3.1 Agent Runtime 主线正确

- `src/fuanagent/agent/loop.py` 已形成标准的 `LLM -> tool calls -> tool execution -> final response` 闭环。
- `src/fuanagent/agent/tools/` 内的工具注册方式清晰，便于后续扩展。
- `exec` 工具已经具备审批、Playwright 策略、输出证据和审计写入，属于当前代码中最成熟的一块。

### 3.2 Discord-first 策略合理

- 当前只做单用户、单主渠道优先，这与项目体量匹配。
- Discord 已支持 `/ask`、`/reset`、`/new`、`/sessions`、`/switch`、`/status`，说明“会话管理”已不是口号，而是可用功能。

### 3.3 控制面与排障面已经成型

- `src/fuanagent/control_plane/service.py` 提供了最小 WS 协议。
- `src/fuanagent/web_console/service.py` 提供了最小只读控制台。
- `src/fuanagent/doctor.py` 已覆盖配置、渠道、Web 工具、控制面、Web 控制台和命令检查。

### 3.4 数据层不是临时拼接

- `src/fuanagent/session/manager.py` 已经抽象出会话存储边界。
- `src/fuanagent/storage/sqlite_store.py` 已经承担会话、记忆、审计索引的统一数据库职责。

## 4. 与 OpenClaw 的关键差距

### 4.1 缺少独立路由层

- `FuanBOT` 当前的会话键是 `channel:chat_id[:session_id]`，适合单渠道场景，但还不是平台级路由模型。
- `openclaw` 已经把“渠道、账号、peer、guild、角色、默认 agent”变成了显式决策链，见 `openclaw/src/routing/resolve-route.ts`。
- 这意味着 `FuanBOT` 现在还是“渠道驱动的 agent”，而不是“路由驱动的 runtime”。

### 4.2 缺少插件系统

- `FuanBOT` 目前有 skills，但没有真正的插件注册、配置校验、发现、启停和覆盖规则。
- `openclaw` 的完整度很大一部分来自插件系统，而不只是渠道多。

### 4.3 缺少多渠道统一抽象

- `FuanBOT` 现在只有 Discord，一个 `ChannelManager` 负责最小收发分发。
- `openclaw` 的渠道层、扩展层、路由层、会话层是拆开的，所以后续扩展不会持续侵入主流程。

### 4.4 Subagent 还不是完整编排系统

- 当前 `src/fuanagent/agent/subagent.py` 已支持基本后台任务、状态查询和同标签复用 running task。
- 但还缺少：统一 runtime 继承、自动回推摘要、超时治理、恢复语义、会话重启后的状态降级。

### 4.5 配置与运维成熟度不足

- `openclaw` 的配置校验、迁移、自动启用、插件装配、网关启动都属于成熟平台范式。
- `FuanBOT` 当前的配置层是轻量可用，但离“长期运行工程”还有距离。

## 5. 冗余与建议清理项

### 5.1 明显冗余

- `main.py` 是孤儿入口，真实入口已经是 `fuanagent.cli.commands:app`。
- `src/fuanagent/cli/commands.py` 中 `agent` 和 `gateway` 两条命令各自手工构建了一遍 `AgentLoop(...)`，存在装配重复。

### 5.2 文档状态

- 本次评估时曾发现总览、Discord 文档与历史分析存在漂移。
- 上述文档已于 2026-03-06 同步修订，当前应以最新版本为准。

### 5.3 中期可能演变为负担的点

- `jsonl + sqlite` 双后端在当前阶段合理，但如果继续堆功能而不冻结默认策略，会逐渐变成维护负担。

## 6. 为什么 OpenClaw 看起来更完整

`openclaw` 的“完整感”主要来自以下几类能力已经平台化，而不是简单因为文件更多：

- Gateway 启动与运行时装配统一。
- 路由模型独立且可组合。
- 插件系统承担扩展责任。
- 多渠道共享统一运行语义。
- 会话、路由、控制 UI、运维、安全、诊断彼此连通。

对应参考：

- `openclaw/src/gateway/server.impl.ts`
- `openclaw/src/routing/resolve-route.ts`
- `openclaw/src/plugins/loader.ts`
- `openclaw/README.md`

## 7. 本次判断的依据

### 7.1 FuanBOT 关键代码位置

- `src/fuanagent/agent/loop.py`
- `src/fuanagent/agent/tools/shell.py`
- `src/fuanagent/channels/discord/discord_channel.py`
- `src/fuanagent/control_plane/service.py`
- `src/fuanagent/web_console/service.py`
- `src/fuanagent/session/manager.py`
- `src/fuanagent/storage/sqlite_store.py`
- `src/fuanagent/agent/subagent.py`

### 7.2 OpenClaw 对标位置

- `openclaw/src/gateway/server.impl.ts`
- `openclaw/src/routing/resolve-route.ts`
- `openclaw/src/plugins/loader.ts`
- `openclaw/README.md`

### 7.3 本地验证

- 日期：2026-03-06
- 命令：`.\.venv\Scripts\python.exe -m pytest tests -q`
- 结果：`71 passed`
- 备注：Windows 环境下 `tmp_path` 访问临时目录时需要提权复跑，同一命令提权后验证通过。

## 8. 后续开发建议

未来两周建议聚焦以下四件事：

1. 提取统一 runtime 装配，停止在 CLI 命令中重复拼装运行对象。
2. 补齐 Subagent 闭环，让它具备结果回推、状态播报和配置继承。
3. 引入最小路由抽象，为后续多渠道或多 agent 留接口。
4. 冻结存储策略，明确 `sqlite` 与 `jsonl` 的定位，减少未来维护成本。

结论可以概括为一句话：

> `FuanBOT` 目前方向没偏，但已经到了“先补平台骨架、再继续长功能”的节点。

