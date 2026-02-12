"""Discord channel integration."""

from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from typing import Dict, Optional

import discord
from discord import app_commands
from discord.ext import commands

from fuanagent.bus import InboundMessage, MessageBus, OutboundMessage
from fuanagent.channels.base import BaseChannel
from fuanagent.config.schema import DiscordConfig


@dataclass
class PendingReply:
    interaction: discord.Interaction
    future: asyncio.Future[str]


class FuanAgentBot(commands.Bot):
    def __init__(self, config: DiscordConfig, bus: MessageBus) -> None:
        intents = discord.Intents.default()
        intents.message_content = True

        super().__init__(
            command_prefix=config.prefix or "!",
            intents=intents,
            help_command=None,
        )

        self.config = config
        self.bus = bus
        self.pending: Dict[str, PendingReply] = {}

    async def setup_hook(self) -> None:
        await self.add_cog(DiscordCommands(self))
        if self.config.sync_commands:
            if self.config.allow_guilds:
                guild = discord.Object(id=int(self.config.allow_guilds[0]))
                await self.tree.sync(guild=guild)
            else:
                await self.tree.sync()

    async def on_ready(self) -> None:
        if self.user:
            print(f"Discord bot ready: {self.user} (guilds={len(self.guilds)})")

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return

        if not self._is_allowed_message(message):
            return

        inbound = InboundMessage(
            channel="discord",
            sender_id=str(message.author.id),
            chat_id=str(message.channel.id),
            content=message.content,
            metadata={
                "guild_id": str(message.guild.id) if message.guild else None,
                "channel_id": str(message.channel.id),
                "message_id": str(message.id),
            },
        )
        await self.bus.publish_inbound(inbound)

    def _is_allowed_message(self, message: discord.Message) -> bool:
        if self.config.allow_guilds:
            if not message.guild or str(message.guild.id) not in self.config.allow_guilds:
                return False

        if self.config.allow_channels:
            if str(message.channel.id) not in self.config.allow_channels:
                return False

        if self.config.allow_from:
            if str(message.author.id) not in self.config.allow_from:
                return False

        return True


class DiscordCommands(commands.Cog):
    def __init__(self, bot: FuanAgentBot) -> None:
        self.bot = bot

    @app_commands.command(name="ask", description="Ask FuanAgent a question")
    async def ask(self, interaction: discord.Interaction, question: str) -> None:
        if not self._is_allowed_interaction(interaction):
            await interaction.response.send_message("Not allowed", ephemeral=True)
            return

        await interaction.response.defer(thinking=True)
        request_id = str(interaction.id)
        future: asyncio.Future[str] = asyncio.get_running_loop().create_future()
        self.bot.pending[request_id] = PendingReply(interaction=interaction, future=future)

        inbound = InboundMessage(
            channel="discord",
            sender_id=str(interaction.user.id),
            chat_id=str(interaction.channel_id),
            content=question,
            metadata={
                "guild_id": str(interaction.guild_id) if interaction.guild_id else None,
                "channel_id": str(interaction.channel_id),
                "reply_to": request_id,
            },
        )
        await self.bot.bus.publish_inbound(inbound)

        response = await future
        await interaction.followup.send(response)

    @app_commands.command(name="reset", description="Reset current conversation")
    async def reset(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message("Conversation reset (not implemented)")

    @app_commands.command(name="status", description="Show bot status")
    async def status(self, interaction: discord.Interaction) -> None:
        latency_ms = int(self.bot.latency * 1000)
        await interaction.response.send_message(f"OK (latency {latency_ms}ms)")

    def _is_allowed_interaction(self, interaction: discord.Interaction) -> bool:
        if self.bot.config.allow_guilds:
            if not interaction.guild_id or str(interaction.guild_id) not in self.bot.config.allow_guilds:
                return False

        if self.bot.config.allow_channels:
            if not interaction.channel_id or str(interaction.channel_id) not in self.bot.config.allow_channels:
                return False

        if self.bot.config.allow_from:
            if str(interaction.user.id) not in self.bot.config.allow_from:
                return False

        return True


class DiscordChannel(BaseChannel):
    name = "discord"

    def __init__(self, config: DiscordConfig, bus: MessageBus) -> None:
        super().__init__(bus)
        self.config = config
        self.bot: Optional[FuanAgentBot] = None
        self._bot_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        if not self.config.enabled:
            return

        token = self._get_token()
        if not token:
            raise RuntimeError("Discord token not configured")

        self.bot = FuanAgentBot(self.config, self.bus)
        print("Starting Discord channel...")
        self._bot_task = asyncio.create_task(self.bot.start(token))
        self._bot_task.add_done_callback(self._handle_task_result)

    async def stop(self) -> None:
        if self.bot:
            await self.bot.close()
        if self._bot_task:
            self._bot_task.cancel()

    async def send(self, msg: OutboundMessage) -> None:
        if not self.bot:
            return

        reply_to = msg.reply_to or msg.metadata.get("reply_to") if msg.metadata else None
        if reply_to and reply_to in self.bot.pending:
            pending = self.bot.pending.pop(reply_to)
            if not pending.future.done():
                pending.future.set_result(msg.content)
            return

        if not msg.chat_id:
            return

        channel = self.bot.get_channel(int(msg.chat_id))
        if channel is None:
            return

        send = getattr(channel, "send", None)
        if not callable(send):
            return

        for chunk in _chunk_text(msg.content, 2000):
            await send(chunk)

    def _get_token(self) -> Optional[str]:
        return self.config.token or os.getenv("BOT_TOKEN") or os.getenv("DISCORD_BOT_TOKEN")

    def _handle_task_result(self, task: asyncio.Task) -> None:
        try:
            task.result()
        except asyncio.CancelledError:
            return
        except Exception as exc:
            print(f"Discord bot task failed: {exc}")


def _chunk_text(text: str, limit: int) -> list[str]:
    if len(text) <= limit:
        return [text]
    return [text[i : i + limit] for i in range(0, len(text), limit)]
