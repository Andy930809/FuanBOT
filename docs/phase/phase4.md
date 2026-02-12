# Phase 4 - 高级特性执行记录

本阶段记录每个已上线功能的作用、实现路线与遇到的问题。

## 1) 子Agent系统

1. 作用
- 通过子任务并行处理复杂请求，结果写入会话。

2. 实现路线
- 新增 `SubagentManager`，基于独立 `AgentLoop` 执行任务。
- 子任务完成后写入同一 session。

3. 遇到的问题
- 无阻断问题。

## 2) spawn 工具

1. 作用
- 允许通过工具调用派生子任务。

2. 实现路线
- `spawn` 工具对接 `SubagentManager`。
- 通过上下文传递 session_key，结果写入会话。

3. 遇到的问题
- 无阻断问题。

## 3) Cron 定时任务

1. 作用
- 静态定义的定时任务可周期执行。

2. 实现路线
- 新增 `CronService` 与 `CronTask`。
- 通过 config 静态定义 schedule/prompt/session_key。

3. 遇到的问题
- 无阻断问题。

## 4) Heartbeat

1. 作用
- 输出运行时心跳与队列统计到日志。

2. 实现路线
- 新增 `HeartbeatService`，周期写 log。

3. 遇到的问题
- 无阻断问题。

## 5) 测试与验收

1. 作用
- 确保子任务、cron、heartbeat 等行为正常。

2. 实现路线
- 新增 `test_subagent.py`、`test_cron.py`、`test_heartbeat.py`。
- 运行 `uv run pytest`。

3. 遇到的问题
- 无阻断问题。
