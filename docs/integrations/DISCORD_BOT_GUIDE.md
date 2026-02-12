# Discord Bot 完整開發指南

> 本指南詳細說明如何使用Discord Bot與FuanAgent進行通信
> 適合其他智能體參考和擴展

---

## 📋 目錄

1. [快速開始](#快速開始)
2. [Discord開發者門戶設置](#discord開發者門戶設置)
3. [安裝與配置](#安裝與配置)
4. [基本Bot實現](#基本bot實現)
5. [斜杠命令](#斜杠命令)
6. [與FuanAgent集成](#與fuanagent集成)
7. [進階功能](#進階功能)
8. [最佳實踐](#最佳實踐)
9. [故障排除](#故障排除)

---

## 快速開始

這是一個最簡單的Discord Bot示例，可以在5分鐘內運行：

```python
import discord
from discord.ext import commands

# 設置intents（告訴Discord需要接收哪些事件）
intents = discord.Intents.default()
intents.message_content = True  # 接收消息內容

# 創建bot
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'✅ Bot已登錄: {bot.user.name}')

@bot.command()
async def hello(ctx):
    await ctx.send('你好！我是FuanAgent的Discord Bot')

@bot.command()
async def ask(ctx, *, question: str):
    """向FuanAgent提問"""
    response = f"你問: {question}\n🤖 FuanAgent: 這是演示回應"
    await ctx.send(response

# 運行bot
bot.run('YOUR_BOT_TOKEN_HERE')
```

---

## Discord開發者門戶設置

### 1. 創建應用

1. 訪問 [Discord Developer Portal](https://discord.com/developers/applications)
2. 點擊 **"New Application"**
3. 輸入應用名稱（如：FuanAgent）
4. 點擊 **"Create"**

### 2. 創建Bot用戶

1. 在應用頁面，點擊左側菜單的 **"Bot"**
2. 點擊 **"Add Bot"** 按鈕
3. 確認創建

### 3. 配置Bot設置

在Bot設置頁面：

```
✅ Public Bot：勾選（如果你希望別人可以添加）
✅ Server Members Intent：勾選（可選，但需要高級機器人權限）
✅ Message Content Intent：勾選（必須，接收消息內容）
✅ Presence Intent：勾選（可選，用於獲取在線狀態）
```

### 4. 重置並獲取Token

1. 點擊 **"Reset Token"** 按鈕
2. 複製生成的token（格式：`MTAw...` 或 `MTI...`）
3. **⚠️ 重要**: 不要與任何人分享你的token！

### 5. 為Bot賦予權限並邀請

#### 方法1: 使用OAuth2 URL生成器

1. 點擊左側菜單 **"OAuth2"** -> **"URL Generator"**
2. 在Scopes部分選擇：
   - `bot`
3. 在Bot Permissions部分選擇：
   - `Send Messages`
   - `Read Messages/View Channels`
   - `Embed Links`
   - `Attach Files`
   - `Add Reactions`
   - `Use Slash Commands`
4. 複製生成的URL並在瀏覽器中打開
5. 選擇要邀請Bot的服務器

#### 方法2: 生成邀請鏈接

```
https://discord.com/api/oauth2/authorize?client_id=YOUR_CLIENT_ID&permissions=2147483647&scope=bot
```

替換 `YOUR_CLIENT_ID` 為你的應用ID（在General Information頁面）

---

## 安裝與配置

### 安裝discord.py

```bash
# 基本安裝
pip install discord.py

# 與FuanAgent一起安裝
pip install -e ".[discord]"
```

### 環境變量配置（推薦）

創建 `.env` 文件：

```env
DISCORD_BOT_TOKEN=your_bot_token_here
DISCORD_PREFIX=!  # 命令前綴，默認!
```

然後在代碼中讀取：

```python
import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv('DISCORD_BOT_TOKEN')
PREFIX = os.getenv('DISCORD_PREFIX', '!')
```

### FuanAgent配置

在 `~/.fuanagent/config.json` 中添加：

```json
{
  "channels": {
    "discord": {
      "enabled": true,
      "token": "your_bot_token_here",
      "prefix": "!",
      "allowFrom": ["USER_ID_1", "USER_ID_2"],
      "admins": ["ADMIN_USER_ID"]
    }
  }
}
```

---

## 基本Bot實現

### 完整的結構化Bot

```python
import discord
from discord.ext import commands
import logging

# 配置日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class FuanAgentBot(commands.Bot):
    """FuanAgent Discord Bot主類"""

    def __init__(self, config):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True  # 如果需要成員事件
        intents.presences = True  # 如果需要狀態事件

        super().__init__(
            command_prefix=config.get('prefix', '!'),
            intents=intents,
            help_command=commands.DefaultHelpCommand(),
            activity=discord.Activity(
                type=discord.ActivityType.listening,
                name="!"
            )
        )

        self.config = config

    async def setup_hook(self):
        """Bot啟動時執行"""
        logger.info("🔧 正在設置bot...")
        # 在這裡加載cogs、數據庫連接等

    async def on_ready(self):
        """Bot就緒事件"""
        logger.info(f"✅ Bot已登錄: {self.user.name} (ID: {self.user.id})")
        logger.info(f"📊 在 {len(self.guilds)} 個服務器中")
        logger.info(f"👥 總用戶數: {sum(g.member_count for g in self.guilds)}")

    async def on_guild_join(self, guild):
        """加入服務器事件"""
        logger.info(f"📥 加入服務器: {guild.name} (ID: {guild.id})")

    async def on_member_join(self, member):
        """成員加入事件"""
        channel = member.guild.system_channel
        if channel:
            await channel.send(f"歡迎 {member.mention}！輸入 `!help` 查看可用命令")

# 主Bot實例
bot = FuanAgentBot(config)

@bot.event
async def on_message(message):
    """消息處理事件"""
    logger.info(f"📨 來自 {message.author}: {message.content[:50]}")

    # 忽略bot自己的消息
    if message.author.bot:
        return

    # 允許列表檢查
    if message.guild_id:
        # 在服務器中的消息處理
        pass
    else:
        # DM中的消息處理
        pass

    # 處理命令
    await bot.process_commands(message)

@bot.event
async def on_command_error(ctx, error):
    """命令錯誤處理"""
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"⚠️ 缺少參數: {error.param}")
    elif isinstance(error, commands.BadArgument):
        await ctx.send(f"⚠️ 參數錯誤: {error}")
    else:
        logger.error(f"❌ 命令錯誤: {error}")
        await ctx.send(f"❌ 發生錯誤: {str(error)}")

if __name__ == '__main__':
    config = {"prefix": "!"}
    bot_instance = FuanAgentBot(config)
    bot_instance.run("YOUR_BOT_TOKEN")
```

---

## 斜杠命令

斜杠命令（Slash Commands）是Discord現代化的命令方式，提供更好的用戶體驗。

### 創建斜杠命令

```python
import discord
from discord import app_commands
from discord.ext import commands

class SlashCommands(commands.Cog):
    """斜杠命令模組"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="hello", description="打招呼")
    async def hello(self, interaction: discord.Interaction):
        """打招呼命令"""
        await interaction.response.send_message("你好！👋")

    @app_commands.command(name="ask", description="向FuanAgent提問")
    async def ask(
        self,
        interaction: discord.Interaction,
        question: str
    ):
        """
        向FuanAgent提問

        Args:
            interaction: Discord交互對象
            question: 你想問的問題
        """
        await interaction.response.defer()  # 延遲響應

        # 這裡調用FuanAgent
        response = f"🤖 FuanAgent 針對你的問題: {question}\n\n這是一個演示回應"

        await interaction.followup.send(response)

    @app_commands.command(name="status", description="查看FuanAgent狀態")
    async def status(self, interaction: discord.Interaction):
        """查看狀態"""
        embed = discord.Embed(
            title="🤖 FuanAgent 狀態",
            color=discord.Color.blue()
        )
        embed.add_field(name="狀態", value="✅ 在線", inline=True)
        embed.add_field(name="服務器數", value=str(interaction.client.guilds), inline=True)
        embed.add_field(name="延遲", value=f"{round(interaction.client.latency * 1000)}ms", inline=True)

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="reset", description="重置當前對話")
    async def reset(self, interaction: discord.Interaction):
        """重置對話"""
        await interaction.response.send_message("🔄 對話已重置")

# 註冊Cog
async def setup(bot: commands.Bot):
    await bot.add_cog(SlashCommands(bot))
```

### 同步斜杠命令

斜杠命令需要在Discord註冊（同步）後才能使用：

```python
# 同步到當前服務器
@commands.is_owner()
@bot.command(name='sync')
async def sync(ctx: commands.Context):
    """同步斜杠命令到當前服務器"""
    synced = await ctx.bot.tree.sync(guild=ctx.guild)
    await ctx.send(f"✅ 已同步 {len(synced)} 個斜杠命令")

# 同步到所有服務器（謹慎使用）
@commands.is_owner()
@bot.command(name='sync-global')
async def sync_global(ctx: commands.Context):
    """同步斜杠命令到全局"""
    synced = await ctx.bot.tree.sync()
    await ctx.send(f"✅ 已全局同步 {len(synced)} 個斜杠命令")
```

### 帶選項的斜杠命令

```python
@app_commands.command(name="search", description="搜索信息")
@app_commands.describe(
    query="搜索關鍵詞",
    limit="結果數量限制"
)
@app_commands.choices(limit=[
    app_commands.Choice(name="5個結果", value=5),
    app_commands.Choice(name="10個結果", value=10),
    app_commands.Choice(name="20個結果", value=20),
])
async def search(
    self,
    interaction: discord.Interaction,
    query: str,
    limit: int = 10
):
    """搜索命令帶選項"""
    # 封裝在try-except中
    try:
        # 實現搜索邏輯
        results = []  # 你的搜索結果

        if not results:
            await interaction.response.send_message("❌ 未找到結果")
            return

        # 格式化結果
        response = f"🔍 搜索「{query}」的結果 (前{limit}個):\n\n"
        for i, result in enumerate(results[:limit], 1):
            response += f"{i}. {result}\n"

        await interaction.response.send_message(response)

    except Exception as e:
        await interaction.response.send_message(f"❌ 搜索失敗: {str(e)}")
```

---

## 與FuanAgent集成

### 集成架構

```
Discord用戶
    ↓ (消息/命令)
Discord Bot (discord.py)
    ↓ (消息總線)
MessageBus
    ↓
AgentLoop (FuanAgent)
    ↓
LLM響應
    ↓ (消息總線)
Discord Bot
    ↓
Discord用戶
```

### Discord渠道實現

在FuanAgent中創建 `fuanagent/channels/discord/discord_channel.py`:

```python
"""
Discord渠道實現，集成到FuanAgent消息總線
"""

import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional, Dict, Any

from fuanagent.channels.base import BaseChannel
from fuanagent.bus.events import InboundMessage, OutboundMessage
from fuanagent.bus.queue import MessageBus
from fuanagent.config.schema import DiscordConfig
import logging

logger = logging.getLogger(__name__)

class FuanAgentDCBot(commands.Bot):
    """FuanAgent的Discord Bot"""

    def __init__(self, config: DiscordConfig, bus: MessageBus):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True

        super().__init__(
            command_prefix=config.prefix or '!',
            intents=intents,
            help_command=None  # 使用我們自己的幫助
        )

        self.config = config
        self.bus = bus
        self.agent_message_handler: Optional[callable] = None

    async def on_ready(self):
        """Bot就緒"""
        logger.info(f"✅ Discord bot ready: {self.user.name}")
        logger.info(f"📊 Connected to {len(self.guilds)} servers")

    async def on_message(self, message: discord.Message):
        """處理消息"""
        # 忽略bot自己的消息
        if message.author.bot:
            return

        # 檢查允許列表
        sender_id = str(message.author.id)

        # DM消息
        if message.guild is None:
            # DM處理
            if self._is_allowed(sender_id):
                await self._forward_to_agent(
                    sender_id=sender_id,
                    chat_id=sender_id,
                    content=message.content,
                    metadata={
                        'is_dm': True,
                        'username': message.author.name,
                        'message_id': message.id
                    }
                )
        else:
            # 服務器消息
            if self._is_allowed(message.guild):
                await self._forward_to_agent(
                    sender_id=f"{message.guild.id}:{sender_id}",
                    chat_id=str(message.channel.id),
                    content=message.content,
                    metadata={
                        'is_dm': False,
                        'guild_id': str(message.guild.id),
                        'guild_name': message.guild.name,
                        'channel_id': str(message.channel.id),
                        'channel_name': message.channel.name,
                        'username': message.author.name,
                        'message_id': message.id
                    }
                )

    def _is_allowed(self, identifier: str) -> bool:
        """檢查是否在允許列表中"""
        if not self.config.allow_from:
            return True
        return identifier in self.config.allow_from

    async def _forward_to_agent(
        self,
        sender_id: str,
        chat_id: str,
        content: str,
        metadata: Dict[str, Any]
    ):
        """轉發消息到FuanAgent"""
        msg = InboundMessage(
            channel='discord',
            sender_id=sender_id,
            chat_id=chat_id,
            content=content,
            metadata=metadata
        )
        await self.bus.publish_inbound(msg)

    async def send_message(self, chat_id: str, content: str, **kwargs):
        """發送消息到Discord"""
        try:
            # 嘗試通過ID獲取channel
            channel = self.get_channel(int(chat_id))
            if channel:
                # 發送文本消息
                if len(content) <= 2000:
                    await channel.send(content[:2000])
                else:
                    # 超過2000字符，分割發送
                    chunks = [content[i:i+2000] for i in range(0, len(content), 2000)]
                    for chunk in chunks:
                        await channel.send(chunk)
                    logger.info(f"📤 Sent {len(chunks)} chunks to {chat_id}")
        except Exception as e:
            logger.error(f"❌ Failed to send message: {e}")

# 斜杠命令
class DiscordCommands(commands.Cog):
    """Discord命令"""

    def __init__(self, bot: FuanAgentDCBot):
        self.bot = bot

    @app_commands.command(name="ask", description="向FuanAgent提問")
    async def ask(self, interaction: discord.Interaction, question: str):
        """向FuanAgent提問"""
        await interaction.response.defer(thinking=True)

        # 轉發到agent
        chat_id = str(interaction.channel_id)
        sender_id = str(interaction.user.id)

        # 創建臨時消息處理用於等待回復
        response = await self.bot.agent_message_handler(
            question,
            sender_id=sender_id,
            chat_id=chat_id
        ) if self.bot.agent_message_handler else "Agent handler not set"

        await interaction.followup.send(f"🤖 {response}")

    @app_commands.command(name="help", description="顯示幫助")
    async def help(self, interaction: discord.Interaction):
        """顯示幫助"""
        embed = discord.Embed(
            title="🤖 FuanAgent Discord Bot 命令",
            description="可用命令列表",
            color=discord.Color.blue()
        )
        embed.add_field(
            name="/ask <問題>",
            value="向FuanAgent提問",
            inline=False
        )
        embed.add_field(
            name="/status",
            value="查看FuanAgent狀態",
            inline=False
        )
        embed.add_field(
            name="/reset",
            value="重置當前對話",
            inline=False
        )

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="reset", description="重置對話")
    async def reset(self, interaction: discord.Interaction):
        """重置對話"""
        await interaction.response.send_message(
            f"✅ 對話已重置！\n請使用 `/ask` 開始新對話"
        )

    @app_commands.command(name="status", description="查看狀態")
    async def status(self, interaction: discord.Interaction):
        """查看狀態"""
        embed = discord.Embed(
            title="🤖 FuanAgent 狀態",
            color=discord.Color.green()
        )
        embed.add_field(name="狀態", value="✅ 在線", inline=True)
        embed.add_field(
            name="服務器",
            value=str(len(self.bot.guilds)),
            inline=True
        )
        embed.add_field(
            name="延遲",
            value=f"{self.bot.latency*1000:.0f}ms",
            inline=True
        )

        await interaction.response.send_message(embed=embed)

async def setup(bot: FuanAgentDCBot):
    """設置命令"""
    await bot.add_cog(DiscordCommands(bot))
```

### Discord渠道實現

在 `fuanagent/channels/discord/__init__.py`:

```python
"""Discord渠道"""
from .discord_channel import DiscordChannel, FuanAgentDCBot

__all__ = ['DiscordChannel', 'FuanAgentDCBot']
```

在 `fuanagent/channels/discord/discord_channel.py`:

```python
"""Discord渠道主類的完整實現"""

import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import logging

from fuanagent.channels.base import BaseChannel
from fuanagent.bus.events import InboundMessage, OutboundMessage
from fuanagent.bus.queue import MessageBus
from fuanagent.config.schema import DiscordConfig

logger = logging.getLogger(__name__)

class DiscordChannel(BaseChannel):
    """Discord渠道"""

    name = "discord"

    def __init__(self, config: DiscordConfig, bus: MessageBus):
        super().__init__(config, bus)
        self.bot = None
        self._running = False

    async def start(self) -> None:
        """啟動Discord bot"""
        if not self.config.enabled:
            logger.warning("Discord channel is disabled")
            return

        if not self.config.token:
            logger.error("Discord token not configured")
            return

        logger.info("🚀 Starting Discord channel...")

        self._running = True
        bot = FuanAgentDCBot(self.config, self.bus)

        # 設置回應處理
        bot.agent_message_handler = self._handle_agent_response

        try:
            # 註冊斜杠命令
            await setup(bot)

            # 同步命令（開發環境）
            if self.config.sync_commands:
                await bot.tree.sync()

            await bot.start(self.config.token)

            # 啟動監聽任務
            asyncio.create_task(self._listen_outbound(bot))

            self.bot = bot
            logger.info(f"✅ Discord channel started")

        except Exception as e:
            logger.error(f"❌ Failed to start Discord channel: {e}")
            raise

    async def _listen_outbound(self, bot: FuanAgentDCBot):
        """監聽出站消息並發送到Discord"""
        while self._running:
            try:
                msg = await asyncio.wait_for(
                    self.bus.consume_outbound(),
                    timeout=1.0
                )

                if msg.channel == "discord" or msg.channel == "*":
                    await bot.send_message(
                        chat_id=msg.chat_id,
                        content=msg.content
                    )

            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error in outbound listener: {e}")

    async def _handle_agent_response(self, message: str, sender_id: str, chat_id: str) -> str:
        """處理agent的響應並返回（用於斜杠命令）"""
        # 簡單實現：發送到消息總線並等待回復
        # 實際實現可能需要Future或隊列機制
        inbound = InboundMessage(
            channel='discord',
            sender_id=sender_id,
            chat_id=chat_id,
            content=message,
            metadata={'sync': True}
        )
        await self.bus.publish_inbound(inbound)

        #這裡需要實現等待機制
        #為了演示，返回一個默認值
        return "Agent processing..."

    async def stop(self) -> None:
        """停止Discord bot"""
        logger.info("🛑 Stopping Discord channel...")
        self._running = False

        if self.bot:
            await self.bot.close()

        logger.info("✅ Discord channel stopped")

    async def send(self, msg: OutboundMessage) -> None:
        """發送消息（由總線調用）"""
        if self.bot:
            await self.bot.send_message(
                chat_id=msg.chat_id,
                content=msg.content
            )
```

---

## 進階功能

### Embeds（嵌入消息）

```python
async def send_embed(self, channel_id: int):
    """發送嵌入消息"""
    embed = discord.Embed(
        title="🎉 FuanAgent",
        description="您的個人AI助手",
        color=discord.Color.blue()
    )
    embed.set_author(
        name="FuanAgent Team",
        icon_url="https://example.com/icon.png"
    )
    embed.set_thumbnail(url="https://example.com/thumbnail.png")
    embed.add_field(
        name="功能",
        value="✨ 智能對話\n📝 文件處理\n🔍 網頁搜索",
        inline=True
    )
    embed.add_field(
        name="狀態",
        value="✅ 在線",
        inline=True
    )
    embed.set_footer(
        text="FuanAgent v0.1.0",
        icon_url="https://example.com/footer.png"
    )
    embed.set_image(url="https://example.com/image.png")
    embed.add_field(
        name="更多信息",
        value="[訪問網站](https://fuanagent.com)",
        inline=False
    )

    channel = self.get_channel(channel_id)
    await channel.send(embed=embed)
```

### 文件處理

```python
@bot.command()
async def upload(ctx):
    """上傳文件"""
    file = discord.File("report.pdf", filename="report.pdf")
    await ctx.send("📄 這是報告文件", file=file)

@bot.event
async def on_message(message):
    """處理附件"""
    if message.attachments:
        for attachment in message.attachments:
            file = await attachment.to_file()
            await message.channel.send(
                f"📎 收到文件: {attachment.filename}\n"
                f"📏 大小: {attachment.size} 字節",
                file=file
            )
```

### 反應處理

```python
@bot.command()
async def react(ctx):
    """添加反應"""
    message = await ctx.send("點擊反應！")
    await message.add_reaction("👍")
    await message.add_reaction("👎")

@bot.event
async def on_reaction_add(reaction, user):
    """反應添加事件"""
    if user.bot:
        return

    if reaction.emoji == "👍":
        await reaction.message.channel.send(f"👍 {user.mention} 點讚了！")
```

### 線程化對話

```python
async def on_message(message):
    """處理線程化對話"""
    # 回復並創建線程
    if message.content.startswith("!thread"):
        original_msg = await message.channel.send("Starting thread...")
        thread = await original_msg.create_thread(
            name="Discussion",
            auto_archive_duration=1440  # 1小時
        )
        await thread.send("這是線程中的第一條消息")
```

---

## 最佳實踐

### 1. 日誌記錄

```python
import logging

# 配置日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# 在bot中使用
logger = logging.getLogger(__name__)

@bot.event
async def on_message(message):
    logger.info(f"[{message.guild.name}/{message.channel.name}] "
                f"{message.author}: {message.content}")
```

### 2. 錯誤處理

```python
@bot.event
async def on_command_error(ctx, error):
    """全局錯誤處理"""
    if isinstance(error, commands.CommandNotFound):
        return
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ 缺少參數: {error.param}")
    elif isinstance(error, commands.BadArgument):
        await ctx.send(f"❌ 參數類型錯誤: {error}")
    elif isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"⏰ 冷卻中，請等待 {error.retry_after:.1f} 秒")
    else:
        logger.error(f"未處理的錯誤: {error}")
        await ctx.send("❌ 發生未知錯誤")
```

### 3. 冷卻控制

```python
from discord.ext import commands

# 命令級別冷卻
@bot.command()
@commands.cooldown(1, 10, commands.BucketType.user)  # 每用戶每10秒1次
async def expensive_command(ctx):
    await ctx.send("💰這是一個昂貴的操作")

# 全局冷卻
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.send(
            f"⏰ 冷卻中！請等待 {error.retry_after:.1f} 秒"
        )
```

### 4. 權限檢查

```python
@bot.command()
@commands.has_role("Admin")  # 需要Admin角色
async def admin_only(ctx):
    await ctx.send("👑 你是管理員")

@bot.command()
@commands.is_owner()  # 僅bot擁有者
async def owner_only(ctx):
    await ctx.send("🔒 僅bot擁有者可見")

@bot.command()
@commands.has_permissions(manage_messages=True)  # 需要管理消息權限
async def mod_command(ctx):
    await ctx.send("🛡️ 你有管理權限")
```

### 5. 幫助系統

```python
@bot.group(invoke_without_command=True)
async def help(ctx, command_name=None):
    """自定義幫助命令"""
    if command_name is None:
        # 顯示所有命令
        embed = discord.Embed(
            title="📚 命令列表",
            color=discord.Color.blue()
        )
        for name, command in bot.commands:
            embed.add_field(
                name=f"{bot.command_prefix}{name}",
                value=command.help or "無描述",
                inline=False
            )
        await ctx.send(embed=embed)
    else:
        # 顯示特定命令的幫助
        command = bot.get_command(command_name)
        if command:
            embed = discord.Embed(
                title=f"❓ {bot.command_prefix}{command.name}",
                description=command.help,
                color=discord.Color.blue()
            )
            await ctx.send(embed=embed)
        else:
            await ctx.send("❌ 找不到該命令")

@help.command(name="ask")
async def ask_help(ctx):
    """ask命令的幫助"""
    await ctx.send("""
    ❓ ask命令說明

    用法: /ask <問題>

    示例:
    /ask 天氣怎樣？
    /ask 幫我寫一封郵件

    結果: FuanAgent會回答你的問題。
    """)
```

---

## 故障排除

### 常見問題

#### 1. Bot無法連接

**症狀**: Bot啟動後立即斷開或無法連接

**解決方案**:
- 檢查token是否正確
- 確認bot已在服務器中
- 檢查網路連接
- 查看日誌中的錯誤信息

```python
# 添加詳細日誌
bot = commands.Bot(
    command_prefix='!',
    intents=intents,
    debug=True  # 啟用debug模式
)
```

#### 2. Intents問題

**症狀**: Bot不接收某些事件

**解決方案**:
```python
# 確保正確設置intents
intents = discord.Intents.default()
intents.message_content = True  # 接收消息內容（必須）
intents.members = True  # 接收成員事件
intents.presences = True  # 接收狀態事件

# 同時在Discord Developer Portal中啟用對應的intents
```

#### 3. 命令不執行

**症狀**: 輸入命令沒有反應

**解決方案**:
- 檢查命令前綴是否正確（默認 `!`）
- 檢查 `process_commands` 是否被調用
- 檢查命令是否正確裝飾

```python
@bot.command()
async def test(ctx):
    await ctx.send("命令正常工作！")  # 輸入 !test 應該看到這條消息
```

#### 4. Rate Limit問題

**症狀**: 某些頻繁的操作後出現錯誤

**解決方案**:
```python
# discord.py會自動處理Rate Limit
# 但可以添加全局冷卻
@bot.event
async def on_command(ctx):
    ctx.cooldown = commands.CooldownMapping.from_cooldowns(
        1, 5, commands.BucketType.channel  # 每頻道每5秒1個命令
    )
```

#### 5. Bot權限問題

**症狀**: Bot無法執行某些操作

**解決方案**:
- 確認bot有足夠的權限（Send Messages, Embed Links等）
- 檢查服務器的角色權限設置
- 測試最小權限配置

### 調試技巧

#### 1. 使用debug控制台

```python
import discord

class DebugBot(commands.Bot):
    async def on_error(self, event, *args, **kwargs):
        """捕獲所有錯誤"""
        logger.error(f"Error in {event}: {args[0]}")
        logger.error(f"Exception: {kwargs.get('exception')}")

bot = DebugBot(...)
```

#### 2. 測試消息

```python
@bot.command()
async def test(ctx):
    """測試命令"""
    logger.info(f"Test command invoked by {ctx.author}")
    await ctx.send("測試成功！")
```

#### 3. 監控事件

```python
@bot.event
async def on_guild_join(guild):
    logger.info(f"📥 Joined guild: {guild.name} (ID: {guild.id})")

@bot.event
async def on_guild_remove(guild):
    logger.info(f"📤 Left guild: {guild.name} (ID: {guild.id})")
```

---

## 完整示例

### 最小可運行示例

```python
import discord
from discord.ext import commands
import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MinimalBot(commands.Bot):
    """最小Discord bot"""

    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True

        super().__init__(
            command_prefix='!',
            intents=intents,
            help_command=None
        )

    async def setup_hook(self):
        """啟動時設置"""
        await self.add_cog(BasicCommands(self))
        await self.tree.sync()

    async def on_ready(self):
        """就緒事件"""
        logger.info(f"✅ Bot ready: {self.user}")

class BasicCommands(commands.Cog):
    """基本命令"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command()
    async def hello(self, ctx: commands.Context):
        """打招呼"""
        await ctx.send(f"👋 {ctx.author.mention}")

    @app_commands.command(name="ask")
    async def ask(self, interaction: discord.Interaction, question: str):
        """提問命令"""
        await interaction.response.send_message(f"你的問題: {question}")

async def setup(bot: commands.Bot):
    await bot.add_cog(BasicCommands(bot))

if __name__ == '__main__':
    token = "YOUR_BOT_TOKEN"  # 替換為你的token
    bot = MinimalBot()
    asyncio.run(bot.start(token))
```

---

## 下一步

現在你已經了解了如何使用Discord Bot與FuanAgent通信。接下來你可以：

1. **閱讀FuanAgent文檔**: 了解如何將Discord渠道集成到消息總線
2. **查看MVP_ROADMAP.md**: 了解完整的實施計劃
3. **擴展斜杠命令**: 添加更多FuanAgent相關的功能
4. **實現進階功能**: 文件處理、嵌入消息等
5. **測試和調試**: 確保bot在各種情況下正常運行

如有問題，請查看：
- [Discord.py 文檔](https://discordpy.readthedocs.io/)
- [Discord Developer Portal](https://discord.com/developers/applications)
- [FuanAgent GitHub](https://github.com/your-org/fuanagent)

---

**祝你開發順利！🚀**
