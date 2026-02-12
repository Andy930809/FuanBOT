# Phase 3 - 渠道集成执行记录

本阶段记录每个已上线功能的作用、实现路线与遇到的问题。

## 1) MessageBus 与事件模型

1. 作用
- 解耦渠道与核心处理，统一入站与出站消息流。

2. 实现路线
- 新增 `InboundMessage` / `OutboundMessage` 数据结构。
- 新增 `MessageBus`（inbound/outbound queue + dispatch）。

3. 遇到的问题
- 无阻断问题。

## 2) Channel 抽象与 ChannelManager

1. 作用
- 统一渠道接口与生命周期管理，便于扩展。

2. 实现路线
- `BaseChannel` 抽象定义 `start/stop/send`。
- `ChannelManager` 负责启动、停止与出站分发。

3. 遇到的问题
- 无阻断问题。

## 3) Discord 集成

1. 作用
- 支持 Discord 作为主要通信渠道。

2. 实现路线
- `discord.py` 实现 Bot 与 slash commands。
- 通过 MessageBus 转发消息并回传结果。
- 允许配置 guild/channel allowlist。

3. 遇到的问题
- 无阻断问题。

## 4) Gateway 入口

1. 作用
- 一键启动 MessageBus + Channel + AgentLoop。

2. 实现路线
- 新增 `fuanagent gateway` 命令。

3. 遇到的问题
- 无阻断问题。

## 5) 验收与运行确认

1. 作用
- 记录实际联通与可用性验证结果。

2. 实现路线
- 运行 `uv run fuanagent gateway` 启动。
- 在指定 Discord Guild/Channel 使用 `/ask` 验证回覆。
- `uv run pytest` 确认测试通过。

3. 遇到的问题
- 初次未配置 `channels.discord` 导致 Bot 离线，补齐配置后恢复。
