# Phase 2（V2）：控制平面与自诊断

目标：补你明确提出的“控制面板正常 + 自我诊断”。  
周期建议：2-3 周
最后更新：2026-02-17

## 0. 当前进度（代码已落地）

已完成（本次迭代）：
- 会话管理能力（Discord）已落地：
  - `/new [name]`
  - `/sessions`
  - `/switch <session_id>`
  - `/reset` 仅清理当前活跃会话。
- 会话键已升级为“频道 + 会话 ID”模式（`channel:chat_id:session_id`）。
- WS 控制平面 v1 已落地：
  - 协议：`connect`、`status`、`agent.run`、`events.subscribe`。
  - 运行形态：Gateway 启动时可按配置开启 WS 服务。
- 最小 Web 控制台已落地：
  - 只读状态页与 `/api/status`。
  - 可展示 `gateway_online`、`discord_connected`、队列长度、最近错误。
- `doctor` 命令已落地：
  - 覆盖配置、渠道、Web 工具、控制平面、Web 控制台、运行时命令可用性检查。
- SQLite 存储层 V1 已落地：
  - `storage.backend` 支持 `jsonl/sqlite` 切换。
  - `sqlite` 模式下会话、记忆、exec 审计索引写入同一数据库。
  - 新增 CLI：`storage-query`、`storage-export`。
- 已补充对应测试并通过全量回归：
  - 新增/更新测试覆盖 WS 协议、Web 控制台、doctor、SQLite 会话/记忆/审计、CLI 查询导出。
  - 本地执行 `.\\.venv\\Scripts\\python.exe -m pytest tests -q`，结果 `71 passed`。

未完成（后续迭代）：
- 升级说明模板（`docs/upgrade/`）落地。
- 浏览器自动化最小闭环补测与验收用例补齐。

## 1. 需求映射

对应问卷验收：
1. 控制面板正常。
2. 可以自我诊断状态。
3. 浏览器自动化链路可用（基于 Playwright skills）。
4. Discord 可管理多会话并可手动切换上下文。
5. bot 与 codex 协作过程可追溯、可复盘。
6. 数据存储升级到 SQLite（会话/记忆/审计索引）。

## 2. 开发任务

1. 简化 WS 控制平面 v1
- 提供最小协议：
  - `connect`
  - `status`
  - `agent.run`
  - `events.subscribe`
- 只覆盖单用户、单 agent 场景。

2. 最小 Web 控制台
- 展示实时状态：
  - gateway 在线状态
  - Discord 连接状态
  - 队列长度
  - 最近错误
- 提供只读视图，不做复杂配置编辑。

3. `doctor` 命令
- 检查配置完整性（模型、token、workspace）。
- 检查 Discord 关键配置和连通性。
- 检查 Web 工具 provider 配置状态。
- 检查 Playwright skills 可用性与关键依赖。
- 输出修复建议。

4. 升级说明机制
- 新增 `docs/upgrade/` 模板。
- 每个版本记录行为变化和配置变更。

5. 浏览器自动化最小闭环（skills 路线）
- 保持 `web_search`/`web_fetch` 为默认信息获取路径。
- 当遇到登录、动态渲染或交互流程时，支持切换到 Playwright skills。
- 补充统一失败回退说明（优先 web 工具，失败后切换 skills）。

6. 会话管理能力（Discord）
- 增加 `/new [name]`：在当前频道创建新会话并切换到该会话。
- 增加 `/sessions`：列出当前频道最近会话（含会话 ID、最近更新时间）。
- 增加 `/switch <session_id>`：切换当前频道的活跃会话。
- 保留 `/reset`：仅清理当前活跃会话，不影响同频道其他会话。
- 会话键升级为“频道 + 会话 ID”模式，支持同频道多上下文并存。

7. Codex 终端协作规范（skills 路线）
- 新增 `docs/integrations/CODEX_CLI_GUIDE.md` 作为单一事实源。
- 新增 `codex-terminal-collab` skill（按需加载，不常驻）。
- 每次 `codex` 调用必须输出执行证据：
  - 执行命令
  - 退出码
  - 完整 stdout/stderr 日志路径
- 长任务必须持续播报等待状态，避免静默。
- 危险命令维持审批流程（未批准不执行）。

8. SQLite 存储层 V1（后端升级）
- 存储范围：
  - 会话（Session + Message）
  - 记忆（long-term + daily）
  - exec 审计索引（元数据 + 输出文件路径）
- 详细规格见：`docs/phase/phase2_sqlite_spec.md`。
- 新增显式配置开关：`storage.backend`（`jsonl` / `sqlite`）。
- SQLite 默认路径：`~/.fuanagent/data/fuanbot.db`。
- SQLite 运行参数：
  - `journal_mode = WAL`
  - `synchronous = NORMAL`
- 切换策略：
  - Phase2 采用“仅新数据写入 SQLite”。
  - 旧 JSONL/MEMORY 历史数据在运行时忽略，不做自动迁移。
- 读取与排障能力：
  - 提供 CLI 基础查询（按会话/时间范围/关键词）。
  - 提供最小导出能力（用于备份与排障）。
- 失败策略：
  - SQLite 打不开或写失败时，明确报错并中断，不静默降级。

## 3. 测试任务

- WS 协议契约测试。
- 控制台状态接口测试。
- `doctor` 规则测试。
- 浏览器自动化场景测试（至少 1 个动态页面和 1 个交互流程）。
- Discord 会话管理测试（`/new`、`/sessions`、`/switch`、`/reset`）。
- Codex 协作测试：
  - 每次命令输出落盘可复盘。
  - 长任务等待播报稳定。
  - 危险命令审批链路不回归。
- SQLite 存储测试：
  - `storage.backend=sqlite` 时，会话/记忆/审计索引均可写入数据库。
  - 会话消息可包含完整工具轨迹并可复盘。
  - `/reset` 仅影响当前活跃会话，不影响其他会话与审计索引。
  - CLI 基础查询可按会话、时间、关键词返回结果。
  - CLI 导出可生成最小快照。
  - SQLite 不可写场景可给出明确错误信息。
- V1 核心路径回归测试。

## 4. 验收标准

- 控制台可稳定展示运行状态。
- `doctor` 可识别至少 10 类常见问题并给出修复提示。
- 控制面功能不影响 Discord 主链路稳定性。
- 浏览器自动化验收用例通过：
  - 至少 1 个“web 工具失败后切换 Playwright skills 成功”的任务。
  - 至少 1 个“需真实交互（点击/输入）才能完成”的任务。
- 会话管理验收用例通过：
  - 在同一 Discord 频道内可创建至少 2 个独立会话并互不串话。
  - `/sessions` 可展示会话清单与更新时间。
  - `/switch` 切换后上下文命中正确。
- Codex 协作验收用例通过：
  - 任意一次 `codex` 调用都能返回命令、退出码、完整输出日志路径。
  - 长耗时命令执行期间，至少每 15 秒有等待状态播报。
  - 可从日志文件完整复盘提问与输出，不依赖聊天摘要。
  - 指南文档已沉淀为 skill 并可在运行时按需加载。
- SQLite 存储验收用例通过：
  - `storage.backend` 支持显式切换 `jsonl/sqlite`。
  - `sqlite` 模式下，新会话/记忆/审计索引可稳定写入 `~/.fuanagent/data/fuanbot.db`。
  - 支持按“频道 + 会话 ID”查询会话数据，且消息轨迹完整。
  - 记忆表支持 `long_term/daily` 类型区分。
  - 提供 CLI 基础查询与最小导出能力。
  - SQLite 异常时，不降级回 JSONL，直接返回明确错误。
