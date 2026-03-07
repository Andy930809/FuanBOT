# Phase 2（V2）：控制平面与自诊断

最后更新：2026-03-07
状态：已完成（含存储策略收口）

## 1. 当前进度

已完成：
- Discord 多会话管理已落地：`/new`、`/sessions`、`/switch`、`/reset`。
- 会话键已升级为 `channel:chat_id:session_id`。
- WS 控制平面 v1 已落地：`connect`、`status`、`agent.run`、`events.subscribe`。
- 最小 Web 控制台已落地：状态页与 `/api/status`。
- `doctor` 已落地。
- SQLite 存储层 V1 已落地：会话、记忆、`exec` 审计索引统一入库。
- 存储默认主路径已冻结为 `sqlite`，`jsonl` 仅保留兼容读取。
- CLI 已支持 `storage-query`、`storage-export`。
- `doctor` 已补充存储后端与 SQLite 路径检查。
- Codex 调用链路已支持等待播报、输出证据和审批流程。
- 全量回归已通过：`88 passed`（Phase 2 收口时快照；当前总量见总览文档）。

未完成：
- 升级说明模板（`docs/upgrade/`）尚未建立。
- 浏览器自动化最小闭环尚未形成验收用例。

## 2. 阶段目标

对应阶段验收：
1. 控制面板正常。
2. 可以自我诊断状态。
3. 浏览器自动化链路可用（基于 Playwright skills）。
4. Discord 可管理多会话并可手动切换上下文。
5. bot 与 codex 协作过程可追溯、可复盘。
6. 数据存储升级到 SQLite（会话/记忆/审计索引）。

## 3. 已落地能力

### 3.1 控制平面
- 提供最小 WS 协议。
- 支持远程注入 `agent.run`。
- 支持状态查询和事件订阅。

### 3.2 Web 控制台
- 只读状态页。
- 展示 `gateway_online`、`discord_connected`、队列长度和最近错误。

### 3.3 Discord 会话管理
- `/new [name]`
- `/sessions`
- `/switch <session_id>`
- `/reset` 仅清理当前活跃会话，不影响同频道其他会话。

### 3.4 Codex 协作
- `exec` 会保留完整输出日志。
- 长任务会持续播报等待状态。
- 危险命令需要审批。

### 3.5 SQLite 存储层
- `storage.backend` 支持 `jsonl/sqlite`，其中 `sqlite` 为默认主路径。
- `sqlite` 模式下新数据写入统一数据库；旧 JSONL/MEMORY 文件保留兼容读取，不做自动迁移。
- `storage-query`、`storage-export` 继续作为 SQLite 主路径下的查询与导出入口。
- `doctor` 会明确提示 `jsonl` 仅为兼容模式，并检查 SQLite 路径是否可初始化。

## 4. 残留任务

1. 升级说明机制
- 建立 `docs/upgrade/` 模板。
- 每个版本记录行为变化和配置变更。

2. 浏览器自动化最小闭环
- 保持 `web_search`/`web_fetch` 为默认信息获取路径。
- 登录、动态渲染或交互流程走 Playwright skills。
- 补齐至少 1 个真实交互验收用例。

## 5. 验收记录

本地执行：

```bash
.\\.venv\\Scripts\\python.exe -m pytest tests -q
```

结果：`88 passed`（Phase 2 收口时快照）

## 6. 后续衔接

Phase 2 完成后的重心不应再是继续堆外围功能，而应转向 `Phase 3`：
- 统一 runtime 装配
- 补齐 Subagent 闭环
- 提取最小路由抽象
- 继续安全与稳定性硬化
