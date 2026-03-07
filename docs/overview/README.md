# FuanBOT 文档总览（OpenClaw 对齐版）

最后更新：2026-03-07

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
- 会话：支持 `jsonl/sqlite` 双后端；`sqlite` 已切为默认主路径，`jsonl` 仅保留兼容读取；Discord 会话键已升级为 `channel:chat_id:session_id`。
- 记忆：支持长期记忆与每日笔记；SQLite 为主路径，旧文件型记忆在 SQLite 模式下保留兼容读取。
- Skills：支持扫描、摘要注入和 frontmatter 基础字段。
- 渠道：Discord 已支持普通消息接入、`mentionOnly` 触发、`/ask`、`/status`、`/reset`、`/new`、`/sessions`、`/switch`。
- 控制面：WS 控制平面 v1 已实现，支持 `connect`、`status`、`agent.run`、`events.subscribe`。
- 控制台：最小只读 Web 控制台已实现，提供状态页和 `/api/status`，并限制为 loopback 绑定。
- 访问控制：已提取共享访问策略，Discord 消息、Discord Slash 命令与 Control Plane token 校验开始共用同一层判断。
- `exec` 风控：除危险命令拦截、审批和 Playwright 策略外，已新增高风险命令告警语义，并支持统一默认超时与结果截断配置。
- Web 工具：`web_fetch` 已限制为公共 `http/https` URL，不再允许 loopback、私网和本地宿主机地址。
- 入口与配置：`main.py` 已转发到真实 CLI，`onboard` 默认配置改为复用共享 schema 输出，减少配置漂移。
- 运维：已实现 `doctor`、Cron、Heartbeat、SQLite 查询与导出；`doctor` 已覆盖 workspace、SQLite 路径和关键运行配置检查。
- Subagent：已具备后台任务、状态查询、同标签 running 任务复用、运行中播报，以及完成/失败/取消/超时的结构化自动回推。

当前主要缺口：
- 仅有最小路由抽象，尚未形成完整多渠道矩阵。
- 缺少插件系统和统一扩展治理。
- 缺少 OpenClaw 风格的配对机制、细粒度策略引擎和多渠道矩阵。
- 缺少节点能力（camera/screen/location/canvas）。
- Subagent 仍缺少重启恢复和更细粒度的群聊降噪策略。
- 浏览器自动化仍停留在“skills 补充路径”阶段，尚未形成完整验收闭环。

## 3. 验证结果

2026-03-07 在本地执行：

```bash
.\\.venv\\Scripts\\python.exe -m pytest -q tests
```

结果：`107 passed`。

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

默认会生成 `sqlite` 存储配置；`jsonl` 仅用于兼容读取旧数据。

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

当前版本已经完成 Phase 3 骨架收口，近期优先级明确为：

1. 做长时稳定性与异常恢复验证，而不是回头重做 runtime、route、storage 骨架。
2. 补浏览器自动化闭环验收与升级说明模板。
3. 继续压实 Subagent 重启恢复和群聊降噪策略。
4. 在稳定性数据足够前，不进入 Phase 4 的扩功能工作。
5. 继续沿安全边界补齐更强的 URL 校验、恢复语义和运维治理。

一句话总结：

> FuanBOT 当前方向没偏，Phase 3 的骨架硬化已经收口，下一步应以稳定性验证和验收补齐为主。
