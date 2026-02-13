# Discord 集成现状总结

最后更新：2026-02-13

## 1. 当前已实现

代码位置：`src/fuanagent/channels/discord/discord_channel.py`

已实现能力：
- Discord 消息入站到 `MessageBus`。
- Discord slash command：
  - `/ask`：将问题入站并等待回包。
  - `/status`：返回基础延迟状态。
  - `/reset`：当前仅返回提示文本。
- 出站消息发送与分片（超过 2000 字符自动切分）。
- 基础访问控制：
  - `allowGuilds`
  - `allowChannels`
  - `allowFrom`

目标行为（下一阶段）：
- 默认静默，仅在 `@bot` 或 slash command 时触发 agent。

## 2. 当前未实现或未闭环

- `/reset` 未真实清理会话状态。
- 缺少更细粒度策略（DM policy、group policy、pairing）。
- 缺少 Discord 渠道专项测试文件（当前主要由核心测试覆盖）。
- 缺少嵌入消息、反应、线程等增强操作。

## 3. 运行依赖

- Python 3.11+
- `discord-py` 依赖可用
- 可用的 Discord Bot Token

## 4. 启用步骤

1. 初始化配置：

```bash
fuanagent onboard
```

2. 配置 `~/.fuanagent/config.json`：
- `channels.discord.enabled = true`
- `channels.discord.token = '你的 token'`

3. 启动 gateway：

```bash
fuanagent gateway
```

4. 在 Discord 测试：
- 普通消息。
- `/ask hello`
- `/status`

## 5. 验收建议

最小验收：
1. Bot 可以上线并接收消息。
2. `/ask` 能得到 agent 回复。
3. 长文本回复可自动分片。
4. 白名单限制生效。

## 6. 下一步建议（与 OpenClaw 对齐）

优先级 P0：
- `/reset` 真正清理会话。
- 引入统一策略引擎，Discord 先接入。

优先级 P1：
- 增强 Discord 行为：DM/group 策略、配对机制。
- 增补 Discord 渠道集成测试。
