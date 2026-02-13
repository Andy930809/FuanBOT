# FuanBOT 文档总览（OpenClaw 对齐版）

最后更新：2026-02-13

## 1. 项目定位

FuanBOT 是一个 Python 实现的个人 AI 助手框架，当前目标从“复刻 Nanobot”切换为“做一个可持续演进的 OpenClaw 小型复刻版”。

核心原则：
- 保持小而稳的代码体量，优先交付可运行能力。
- 先实现 OpenClaw 的关键架构思想，再逐步补齐功能面。
- 文档必须与当前代码状态一致，不写“理论完成”。

## 2. 当前基线（代码已验证）

本仓库当前能力（基于 `src/fuanagent` 与 `tests`）：
- Agent 循环与工具调用：已实现。
- 工具：`read_file`、`write_file`、`edit_file`、`list_dir`、`exec`、`spawn`。
- 会话：JSONL 持久化，路径 `~/.fuanagent/sessions`。
- 记忆：`workspace/memory/MEMORY.md` + `workspace/memory/YYYY-MM-DD.md`。
- Skills：扫描并注入摘要，支持 frontmatter 基础字段。
- 渠道：Discord（消息与 `/ask`、`/status`，`/reset` 仍是占位行为）。
- 调度：Cron 静态任务、Heartbeat 运行日志。

已知缺口：
- `message` 工具仍是占位实现。
- 缺少 OpenClaw 风格的统一 WS 控制平面。
- 缺少配对机制、细粒度策略引擎和多渠道矩阵。
- 缺少插件化、节点能力（camera/screen/location/canvas）。

## 3. 验证结果

2026-02-13 在本地执行：

```bash
.\\.venv\\Scripts\\python.exe -m pytest -q tests
```

结果：`23 passed`。

说明：在当前环境下 `tmp_path` 需要提权运行 pytest，已按同命令提权验证通过。

## 4. 文档导航

- 架构差距分析：`docs/analysis/NANOBOT_ANALYSIS.md`
- 总路线图：`docs/roadmap/MVP_ROADMAP.md`
- 决策冻结（问卷结论）：`docs/overview/DECISIONS_20260213.md`
- 分阶段任务：
  - `docs/phase/phase1.md`
  - `docs/phase/phase2.md`
  - `docs/phase/phase3.md`
  - `docs/phase/phase4.md`
- Discord 现状与接入：
  - `docs/integrations/DISCORD_INTEGRATION_SUMMARY.md`
  - `docs/integrations/DISCORD_BOT_GUIDE.md`
  - `docs/integrations/DISCORD_CONFIG_EXAMPLE.md`
- 需求澄清问题清单：`docs/overview/QUESTIONS_FOR_OWNER.md`

## 5. 开发使用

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

## 6. 迁移策略（从 Nanobot 路线切到 OpenClaw 路线）

从本版开始：
- 不再以“对齐 Nanobot 功能清单”为目标。
- 以“OpenClaw 架构要点最小化落地”为主线：
  1. 控制平面能力（协议、状态、路由）。
  2. 安全与访问策略（配对、allowlist、群策略）。
  3. 多渠道与工具生态。

如果需求与路线冲突，以 `docs/overview/QUESTIONS_FOR_OWNER.md` 的确认结果为准。
