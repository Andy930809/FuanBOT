# Discord 配置示例（当前 schema）

最后更新：2026-02-13

## 1. 最小可运行配置

```json
{
  "agents": {
    "defaults": {
      "workspace": "~/.fuanagent/workspace",
      "model": "glm-4.5",
      "max_iterations": 20,
      "max_tokens": 4096,
      "temperature": 0.7
    }
  },
  "providers": {
    "openai": {
      "apiKey": "YOUR_API_KEY",
      "apiBase": "YOUR_API_BASE"
    }
  },
  "channels": {
    "discord": {
      "enabled": true,
      "token": "YOUR_DISCORD_BOT_TOKEN",
      "prefix": "!",
      "allowGuilds": [],
      "allowChannels": [],
      "allowFrom": [],
      "admins": [],
      "sync_commands": false
    }
  },
  "cron": {
    "enabled": false,
    "tasks": []
  },
  "heartbeat": {
    "enabled": true,
    "interval_seconds": 60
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
      "allowGuilds": ["123456789012345678"],
      "allowChannels": ["234567890123456789"],
      "allowFrom": ["345678901234567890"],
      "admins": ["345678901234567890"],
      "sync_commands": false
    }
  }
}
```

说明：
- 推荐至少限制 `allowGuilds` 和 `allowChannels`。
- `allowFrom` 可限制到个人账号或测试账号。

## 3. 字段说明

- `enabled`: 是否启用 Discord 渠道。
- `token`: Discord Bot Token。
- `prefix`: 文本命令前缀（当前主要使用 slash command）。
- `allowGuilds`: 允许的服务器 ID 列表。
- `allowChannels`: 允许的频道 ID 列表。
- `allowFrom`: 允许的用户 ID 列表。
- `admins`: 管理员 ID 列表（当前保留字段）。
- `sync_commands`: 启动时同步 slash command。

## 4. 环境变量方案

当不希望把 token 写入配置时，可使用：
- `BOT_TOKEN`
- `DISCORD_BOT_TOKEN`

示例：

```powershell
$env:DISCORD_BOT_TOKEN='YOUR_DISCORD_BOT_TOKEN'
fuanagent gateway
```

## 5. 验证步骤

1. 启动：

```bash
fuanagent gateway
```

2. 在 Discord 执行：
- `/status`
- `/ask hello`

3. 观察是否收到回复与日志输出。
