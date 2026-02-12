# Phase 2 - 核心功能执行记录

本阶段记录每个已上线功能的作用、实现路线与遇到的问题。

## 1) 完整工具集（文件/命令）

1. 作用
- 提供完整工具集以支撑 Agent 更复杂的任务执行。

2. 实现路线
- 文件工具：新增 `edit_file`、`list_dir`，与既有 `read_file`/`write_file` 一致限制在 workspace。
- Shell 工具：新增 `exec`，包含危险命令拦截、超时与工作目录限制。
- 预留接口：新增 `message` 与 `spawn` 占位工具，待 Phase 3/4 接入。

3. 遇到的问题
- 无阻断问题。

## 2) 会话管理（JSONL）

1. 作用
- 持久化保存每个会话的消息历史，支持恢复与上下文构建。

2. 实现路线
- 使用 `~/.fuanagent/sessions` 作为会话目录。
- 每个会话一个 JSONL 文件，第一行是 metadata，其余为消息记录。
- `SessionManager` 提供 `get_or_create/load/save` 和内存缓存。

3. 遇到的问题
- 无阻断问题。

## 3) 记忆系统（长期 + 每日）

1. 作用
- 提供长期记忆与每日笔记，供系统提示词注入上下文。

2. 实现路线
- 存储目录位于 `workspace/memory/`。
- `MEMORY.md` 存长期记忆，`YYYY-MM-DD.md` 存每日笔记。
- `get_memory_context()` 合并两者返回给 ContextBuilder。

3. 遇到的问题
- 无阻断问题。

## 4) 上下文注入与 CLI 会话

1. 作用
- 将会话历史与记忆注入到对话上下文，保持连续性。

2. 实现路线
- 新增 `ContextBuilder` 生成系统提示词与历史消息。
- CLI 使用 `session_key=cli:direct` 进行会话存储。

3. 遇到的问题
- 无阻断问题。

## 5) Skills 系统

1. 作用
- 提供可扩展的技能描述与按需加载机制，减少上下文膨胀。

2. 实现路线
- 扫描 `workspace/skills` 与内置 `src/fuanagent/skills` 目录。
- 解析 `SKILL.md` frontmatter，生成可用摘要与 always 技能列表。
- 在系统提示中注入 skills 摘要与 always 技能内容。

3. 遇到的问题
- 无阻断问题。

## 6) 进阶功能清单

1. 作用
- 记录可选的进阶能力，便于后续规划。

2. 实现路线
- 新建 `todo.md`，列出会话/记忆/部署等进阶功能。

3. 遇到的问题
- 无阻断问题。
