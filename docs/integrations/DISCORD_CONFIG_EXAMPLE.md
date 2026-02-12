# Discord配置示例

## 基本配置

```json
{
  "channels": {
    "discord": {
      "enabled": true,
      "token": "",
      "prefix": "!",
      "allowFrom": ["USER_ID_1", "USER_ID_2"],
      "allowGuilds": ["GUILD_ID"],
      "allowChannels": ["CHANNEL_ID"],
      "admins": ["ADMIN_USER_ID"],
      "sync_commands": false
    }
  },
  "agents": {
    "defaults": {
      "model": "openai/gpt-4o"
    }
  },
  "providers": {
    "openrouter": {
      "apiKey": "sk-or-xxx"
    }
  }
}
```

## 配置說明

### Discord配置參數

| 參數 | 類型 | 默認值 | 說明 |
|------|------|--------|------|
| `enabled` | boolean | `false` | 是否啟用Discord渠道 |
| `token` | string | `""` | Discord Bot Token（從Discord Developer Portal獲取） |
| `prefix` | string | `"!"` | 文本命令前綴（如 `!help`） |
| `allowFrom` | array | `[]` | 允許的用戶ID列表（空代表允許所有用戶） |
| `allowGuilds` | array | `[]` | 允許的服務器ID列表（空代表允許所有） |
| `allowChannels` | array | `[]` | 允許的頻道ID列表（空代表允許所有） |
| `admins` | array | `[]` | 管理員用戶ID列表（用於管理命令） |
| `sync_commands` | boolean | `false` | 是否在啟動時同步斜杠命令（開發環境） |

### 獲取Bot Token

1. 訪問 [Discord Developer Portal](https://discord.com/developers/applications)
2. 創建或選擇你的應用
3. 點擊「Bot」→「Add Bot」
4. 點擊「Reset Token」並複製生成的token

可以使用 `.env` 的 `BOT_TOKEN`，不必將 token 寫入 config。

### 獲取用戶ID

**方法1**：使用Discord.js庫
```python
import discord

client = discord.Client(intents=discord.Intents.default())
client.run('YOUR_TOKEN')

@client.event
async def on_message(message):
    if message.content == '!id':
        await message.channel.send(f"你的用戶ID: {message.author.id}")
```

**方法2**：啟用開發者模式
1. Discord設置 → Advanced → 開啟Developer Mode
2. 在用戶頭像上右鍵 → Copy ID

## 多渠道支持

### 同時啟用多個渠道

```json
{
  "channels": {
    "discord": {
      "enabled": true,
      "token": "DISCORD_TOKEN",
      "allowFrom": ["user1", "user2"]
    },
    "telegram": {
      "enabled": true,
      "token": "TELEGRAM_TOKEN",
      "allowFrom": ["user1"]
    },
    "whatsapp": {
      "enabled": false,
      "bridgeUrl": "ws://localhost:3001",
      "allowFrom": []
    }
  }
}
```

## Discord Bot命令

### 斜杠命令

| 命令 | 格式 | 說明 |
|------|------|------|
| `/ask` | `/ask <問題>` | 向FuanAgent提問 |
| `/help` | `/help` | 顯示幫助信息 |
| `/reset` | `/reset` | 重置當前對話 |
| `/status` | `/status` | 查看Bot和Agent狀態 |
| `/ping` | `/ping` | 測試連接延遲 |

### 直接聊天

除了斜杠命令，你也可以直接發送消息，FuanAgent會自動回應：

```
你: 天氣怎樣？
Bot: 🤖 FuanAgent: 現在天氣晴朗，溫度22℃，適合外出活動。
```

## Discord Intents配置

確保在Discord Developer Portal中啟用以下Intents：

- ✅ **Message Content Intent**（必需）
- ⚪ **Guild Members Intent**（可選 - 用戶相關功能）
- ⚪ **Guild Presences Intent**（可選 - 在線狀態）

## Bot邀請鏈接生成

### 基本權限

```url
https://discord.com/api/oauth2/authorize?client_id=YOUR_CLIENT_ID&permissions=2147483647&scope=bot
```

### 自定義權限

1. 訪問 [Discord OAuth2 URL Generator](https://discord.com/developers/applications)
2. 選擇權限並複製生成的URL

## 故障排除

### Bot無法連接

- 檢查token是否正確
- 確認bot已在服務器中
- 檢查網路連接

### 消息不會發送

- 檢查Intents是否正確配置
- 確認用戶不在禁止列表中
- 查看Bot 日誌：`journalctl -u fuanagent -f`

### 斜杠命令不工作

- 確認命令已同步（開發環境）
- 檢查Bot有管理員權限
- 嘗試重啟Bot

## 詳展功能

- Embeds消息
- 文件上傳/下載
- 反應和投票
- 線程化對話
- 語音功能

詳細說明請參考：`DISCORD_BOT_GUIDE.md`
