# Discord 配置示例（当前 schema）

最后更新：2026-03-06

## 1. 最小可运行配置

```json
{
  "channels": {
    "discord": {
      "enabled": true,
      "token": "YOUR_DISCORD_BOT_TOKEN",
      "prefix": "!",
      "mentionOnly": true,
      "allowGuilds": [],
      "allowChannels": [],
      "allowFrom": [],
      "admins": [],
      "sync_commands": false
    }
  }
}
```

## 2. 推荐安全配置

```json
{
  "channels": {
    "discord": {
      "enabled": true,
      "token": "YOUR_DISCORD_BOT_TOKEN",
      "prefix": "!",
      "mentionOnly": true,
      "allowGuilds": ["YOUR_GUILD_ID"],
      "allowChannels": ["YOUR_CHANNEL_ID"],
      "allowFrom": ["YOUR_USER_ID"],
      "admins": ["YOUR_USER_ID"],
      "sync_commands": false
    }
  }
}
```

建议：
- 推荐至少限制 `allowGuilds` 和 `allowChannels`。
- `allowFrom` 可限制到个人账号或测试账号。

## 3. 字段说明

- `enabled`：是否启用 Discord 渠道。
- `token`：Discord Bot Token。
- `prefix`：文本命令前缀；当前主要还是消息 + slash command。
- `mentionOnly`：Guild 中是否仅在 mention bot 时触发；DM 不受影响。
- `allowGuilds`：允许的服务器 ID 列表。
- `allowChannels`：允许的频道 ID 列表。
- `allowFrom`：允许的用户 ID 列表。
- `admins`：管理员 ID 列表；当前仍是保留字段。
- `sync_commands`：启动时是否同步 slash command。

## 4. 环境变量方案

若配置文件中未写 `token`，会继续尝试：
- `BOT_TOKEN`
- `DISCORD_BOT_TOKEN`

## 5. 验证步骤

1. 启动网关：

```bash
fuanagent gateway
```

2. 在 Discord 验证：
- `/status`
- `/ask hello`
- `/new demo`
- `/sessions`
- `/switch demo`
- `/reset`
- Guild 中 `@bot hello`

## 6. 说明

当前 schema 对应实现见：
- `src/fuanagent/config/schema.py`
- `src/fuanagent/channels/discord/discord_channel.py`
