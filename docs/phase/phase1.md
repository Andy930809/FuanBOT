# Phase 1（V1）：Discord 可用链路闭环

最后更新：2026-03-06
状态：已完成（归档）

## 1. 阶段目标

把你每天真正会用的链路做稳：
1. Discord 随时可用。
2. 可用 Web 工具做基础信息探索。
3. 支持“把 xxx 加入记忆”并写入长期记忆。
4. 可通过 `exec` 调用本机编程助手，并保留审计证据。

## 2. 已完成交付

- Discord 文本消息接入已落地。
- `mentionOnly` 触发模式已支持。
- `message` 工具已实现“当前渠道回发”。
- Web 工具 v1 已实现：`web_search`、`web_fetch`。
- “加入记忆”语义已支持写入长期记忆。
- `exec` 已支持审计日志、危险命令审批和输出证据。
- `/reset` 已不再是占位行为，而是清理当前活跃会话。

## 3. 对应代码

- `src/fuanagent/agent/loop.py`
- `src/fuanagent/agent/tools/message.py`
- `src/fuanagent/agent/tools/web.py`
- `src/fuanagent/agent/tools/shell.py`
- `src/fuanagent/channels/discord/discord_channel.py`
- `src/fuanagent/agent/memory.py`

## 4. 测试覆盖

Phase 1 相关能力当前已包含在全量测试中，重点覆盖：
- Agent Loop
- Tools
- Discord Channel
- Memory Store
- Provider

执行命令：

```bash
.\\.venv\\Scripts\\python.exe -m pytest tests -q
```

## 5. 当前结论

Phase 1 已不再是待办，而是当前仓库的稳定基线。
后续文档若提到 Phase 1，应默认视为已完成前提，不再重复作为新开发目标。
