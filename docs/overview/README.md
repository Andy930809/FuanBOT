# FuanBOT 文档总览（OpenClaw 对齐版）

最后更新：2026-03-06

## 1. 项目定位

FuanBOT 是一个 Python 实现的单用户个人 AI 助手框架。
当前目标不是复刻 OpenClaw 的全部功能面，而是做一个结构清晰、可持续演进的 `OpenClaw-lite`。

核心原则：
- 保持小而稳的代码体量，优先交付真实可运行链路。
- 先补平台骨架，再继续扩功能面。
- 文档必须与当前代码状态一致，不写“理论完成”。
- 历史问卷和历史决策保留归档，但当前实现以本总览和阶段文档为准。

## 2. 当前基线（代码已验证）

本仓库当前能力（基于 `src/fuanagent` 与 `tests`）：
- Agent 循环与多轮工具调用：已实现。
- 工具：`read_file`、`write_file`、`edit_file`、`list_dir`、`exec`、`message`、`spawn`、`subagent_status`、`web_search`、`web_fetch`。
- 会话：支持 `jsonl/sqlite` 双后端；Discord 会话键已升级为 `channel:chat_id:session_id`。
- 记忆：支持长期记忆与每日笔记；文件后端写入 `workspace/memory`，SQLite 后端写入统一数据库。
- Skills：支持扫描、摘要注入和 frontmatter 基础字段。
- 渠道：Discord 已支持普通消息接入、`mentionOnly` 触发、`/ask`、`/status`、`/reset`、`/new`、`/sessions`、`/switch`。
- 控制面：WS 控制平面 v1 已实现，支持 `connect`、`status`、`agent.run`、`events.subscribe`。
- 控制台：最小只读 Web 控制台已实现，提供状态页和 `/api/status`。
- 运维：已实现 `doctor`、Cron、Heartbeat、SQLite 查询与导出。
- Subagent：已具备后台任务、状态查询和同标签 running 任务复用。

当前主要缺口：
- 缺少独立路由层，仍偏 Discord-first runtime。
- 缺少插件系统和统一扩展治理。
- 缺少 OpenClaw 风格的配对机制、细粒度策略引擎和多渠道矩阵。
- 缺少节点能力（camera/screen/location/canvas）。
- Subagent 还没有完整生命周期闭环（自动回推、超时治理、重启恢复）。
- 浏览器自动化仍停留在“skills 补充路径”阶段，尚未形成完整验收闭环。

## 3. 验证结果

2026-03-06 在本地执行：

```bash
.\\.venv\\Scripts\\python.exe -m pytest -q tests
```

结果：`71 passed`。

说明：
- Windows 环境下 `tmp_path` 访问临时目录时，需要提权复跑同一条 pytest 命令。
- 同一命令提权后已验证通过。

## 4. 文档导航

- 最新现状评估：`docs/analysis/FUANBOT_OPENCLAW_STATUS_REVIEW_20260306.md`
- 历史差距分析（已补更新说明）：`docs/analysis/NANOBOT_ANALYSIS.md`
- 总路线图：`docs/roadmap/MVP_ROADMAP.md`
- 两周重构清单：`docs/roadmap/FUANBOT_OPENCLAW_2_WEEK_REFACTOR_PLAN_20260306.md`
- 决策冻结（历史记录，部分已被后续实现覆盖）：`docs/overview/DECISIONS_20260213.md`
- 需求澄清问卷（历史记录）：`docs/overview/QUESTIONS_FOR_OWNER.md`
- 分阶段文档：
  - `docs/phase/phase1.md`
  - `docs/phase/phase2.md`
  - `docs/phase/phase2_sqlite_spec.md`
  - `docs/phase/phase3.md`
  - `docs/phase/phase4.md`
- Discord 文档：
  - `docs/integrations/DISCORD_INTEGRATION_SUMMARY.md`
  - `docs/integrations/DISCORD_BOT_GUIDE.md`
  - `docs/integrations/DISCORD_CONFIG_EXAMPLE.md`
- Codex 协作：`docs/integrations/CODEX_CLI_GUIDE.md`

## 5. 常用命令

初始化配置：

```bash
fuanagent onboard
```

单次对话：

```bash
fuanagent agent -m 'Hello'
```

启动网关：

```bash
fuanagent gateway
```

运行诊断：

```bash
fuanagent doctor
```

查询 SQLite：

```bash
fuanagent storage-query --kind sessions
```

导出 SQLite 快照：

```bash
fuanagent storage-export --output snapshot.json
```

## 6. 当前开发主线

从当前版本开始，开发优先级明确为：

1. 统一 runtime 装配，减少重复构建逻辑。
2. 补齐 Subagent 闭环，让后台任务真正可观测、可回推、可恢复。
3. 提取最小路由抽象，为后续多渠道或多 agent 留接口。
4. 冻结存储策略和文档描述，减少后续漂移。

一句话总结：

> FuanBOT 当前方向没偏，但已经到了“先补平台骨架、再继续长功能”的节点。
