# Discord 集成现状总结

最后更新：2026-03-07
状态：当前实现说明

## 1. 当前已实现能力

代码位置：`src/fuanagent/channels/discord/discord_channel.py`

已实现：
- Discord 消息入站到 `MessageBus`。
- Guild 场景下支持 `mentionOnly` 触发；DM 默认直接接入。
- 当前频道内多会话管理：
  - `/ask`
  - `/status`
  - `/reset`
  - `/new`
  - `/sessions`
  - `/switch`
- 出站消息发送与自动分片（超过 2000 字符自动切分）。
- 基础访问控制：
  - `allowGuilds`
  - `allowChannels`
  - `allowFrom`
- slash command 响应通过 `reply_to` 与 pending future 闭环返回。
- 消息与 Slash command 已共用共享访问策略判断。
- Discord 会话语义已接入统一最小路由解析。

## 2. 当前行为边界

- `/reset` 会清理当前活跃会话，不影响同频道其他会话。
- `/new` 会创建并切换到新会话。
- `/switch` 不要求预先存在历史会话，也可切到指定 `session_id`。
- `mentionOnly = true` 时：
  - DM 不需要 mention。
  - 群聊需要明确 mention bot 才触发 agent。
- 普通消息与 slash command 都会写入统一会话链路。

## 3. 当前未完成项

- 缺少更细粒度策略（DM policy、group policy、pairing）。
- 缺少线程、反应、嵌入消息等增强动作。
- 缺少更强的运行恢复与重连验证。
- 会话列表当前是运行时内存视图，不是跨重启持久索引。

## 4. 运行依赖

- Python 3.11+
- `discord-py`
- 可用的 Discord Bot Token
- 已配置模型凭据

## 5. 启用步骤

1. 初始化配置：

```bash
fuanagent onboard
```

2. 配置 `~/.fuanagent/config.json`：
- `channels.discord.enabled = true`
- `channels.discord.token = '你的 token'`
- 可选：`channels.discord.mentionOnly = true`

3. 启动 gateway：

```bash
fuanagent gateway
```

4. 在 Discord 验证：
- `@bot hello` 或 DM 直接发送消息
- `/ask hello`
- `/status`
- `/new demo`
- `/sessions`
- `/switch demo`
- `/reset`

## 6. 验收建议

最小验收：
1. Bot 可以上线并接收消息。
2. `/ask` 能得到 agent 回复。
3. 普通消息在 `mentionOnly` 规则下行为正确。
4. 长文本回复可自动分片。
5. `/new`、`/sessions`、`/switch`、`/reset` 行为正确。
6. 白名单限制生效。

## 7. 下一步建议

优先级 P0：
- 补强 Subagent 结果自动回推时的 Discord 表达方式。

优先级 P1：
- 细化 DM/group 策略。
- 增补 Discord 渠道专项测试。
