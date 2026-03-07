# Phase 2 SQLite 存储升级规格（决策版）

最后更新：2026-03-06
状态：已实现（默认主路径已冻结）

## 1. 范围

Phase 2 的 SQLite 存储覆盖以下数据：
1. 会话数据（session + message）
2. 记忆数据（long_term + daily）
3. `exec` 审计索引（命令元数据 + 输出文件路径）

## 2. 当前切换策略

1. 显式后端开关：`storage.backend`，支持 `jsonl` 与 `sqlite`。
2. `sqlite` 已成为默认主路径，也是 `fuanagent onboard` 生成配置的默认值。
3. 当前实现中，选用 `sqlite` 时，新数据只写 SQLite，不自动迁移旧 JSONL/MEMORY 历史数据。
4. `jsonl` 不再作为未来主路径，只保留兼容读取边界。
5. `sqlite` 模式下，若数据库内没有对应会话或记忆记录，可回退读取旧 JSONL/MEMORY 文件。

## 3. SQLite 基线

- 默认目录：`~/.fuanagent/data`
- 默认文件名：`fuanbot.db`
- 默认事务参数：
  - `journal_mode = WAL`
  - `synchronous = NORMAL`
- 并发假设：单进程网关
- 故障策略：数据库不可用时直接报错，不自动降级

## 4. 数据模型约束

- 会话颗粒度：`channel + chat_id + session_id`
- 会话消息保留完整轨迹
- 记忆模型：单表 + `type` 字段（`long_term` / `daily`）
- “加入记忆”默认不去重，保留时间序列
- Phase 2 不做自动删除与 TTL
- 时间统一以 UTC 字段写入

## 5. 审计与输出

- `exec` 审计写入 SQLite 索引。
- 审计表至少包含：
  - 时间
  - 会话
  - 发起用户
  - 命令
  - 工作目录
  - 状态与退出码
  - 输出日志路径
- 完整 stdout/stderr 仍保存在输出日志文件中，不直接写大字段。

## 6. 查询与导出

- 查询入口：CLI 优先。
- 查询范围：会话、记忆、审计。
- 检索方式：基础查询 + `LIKE` 关键词。
- 导出方式：最小 JSON 快照导出，用于排障与备份。

## 7. 兼容行为

- `/reset` 仅清理当前活跃会话。
- `/reset` 不影响同频道其他会话。
- `/reset` 不删除审计索引数据。
- `sqlite` 模式删除会话时，会同时清理同 key 的遗留 JSONL 会话文件。
- `storage-query`、`storage-export` 仅面向 SQLite 主路径；`jsonl` 模式下会明确提示兼容边界。

## 8. 当前结论

SQLite V1 规格已经在代码中落地，且默认主路径已冻结为 `sqlite`。
当前阶段的重点不再是扩张存储形态，而是维持主路径、兼容边界、`doctor` 提示和文档描述的一致性。
