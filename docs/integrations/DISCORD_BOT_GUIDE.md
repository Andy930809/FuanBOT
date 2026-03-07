# Discord 接入指南（FuanBOT 当前实现）

最后更新：2026-03-07

本指南只覆盖仓库当前实现，不包含未来规划特性。

## 1. 功能范围

当前支持：
- Discord 文本消息接入。
- Guild 中按 `mentionOnly` 规则触发，DM 默认直接触发。
- Slash command：
  - `/ask`
  - `/status`
  - `/reset`
  - `/new`
  - `/sessions`
  - `/switch`
- 出站文本分片发送。
- 基础 allowlist 控制。

当前不支持：
- pairing、复杂权限分级。
- 线程、反应、嵌入消息高级动作。
- 跨重启的 Discord 会话目录索引。

## 2. Discord 侧准备

1. 在 Discord Developer Portal 创建应用并添加 Bot。
2. 在 Bot 设置中启用 `Message Content Intent`。
3. 获取 Bot Token。
4. 邀请 Bot 进入目标服务器，并授予最小必要权限：
- 查看频道
- 发送消息
- 使用应用命令

## 3. FuanBOT 配置

配置文件：`~/.fuanagent/config.json`

示例：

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
      "sync_commands": false
    }
  }
}
```

说明：
- `mentionOnly = true` 时，Guild 中需要 `@bot` 才触发；DM 不受影响。
- `allowGuilds` 为空表示不限制服务器。
- `allowChannels` 为空表示不限制频道。
- `allowFrom` 为空表示不限制用户。
- 建议生产环境配置 allowlist，不要全开放。
- `admins` 已不在当前 schema 中，不需要再配置。

Token 读取顺序：
- `channels.discord.token`
- `BOT_TOKEN`
- `DISCORD_BOT_TOKEN`

## 4. 启动方式

1. 初始化配置（首次）：

```bash
fuanagent onboard
```

2. 启动网关：

```bash
fuanagent gateway
```

3. 观察启动日志，确认出现 Discord ready 信息。

## 5. 消息链路说明

入站链路：
1. Discord 消息进入 `FuanAgentBot.on_message`。
2. 经 allowlist 与 `mentionOnly` 判断后，转为 `InboundMessage` 写入 `MessageBus`。
3. `AgentLoop` 消费后生成回复。
4. 回复以 `OutboundMessage` 回到 `DiscordChannel.send`。

slash command 链路：
1. `/ask` 创建 pending future。
2. 入站消息携带 `reply_to`。
3. 出站消息按 `reply_to` 命中 pending，并返回 followup。

会话链路：
1. 每个频道维护一个活跃 `session_id`。
2. `/new` 创建并切换。
3. `/switch` 切换当前活跃会话。
4. `/reset` 只清理当前活跃会话。

## 6. 调试建议

常见问题与排查：

1. Bot 不上线
- 检查 token 是否正确。
- 检查网络和 intents 设置。
- 检查 `enabled` 是否为 `true`。

2. `/ask` 无响应
- 检查 gateway 进程是否还在运行。
- 检查模型配置和 API 凭据。
- 检查 `allowGuilds/allowChannels/allowFrom` 是否误拦截。

3. 群聊普通消息无响应
- 检查是否启用了 `mentionOnly`。
- 检查消息是否正确 mention bot。
- 检查是否被 allowlist 拦截。

4. `/switch` 或 `/sessions` 结果异常
- 检查当前进程是否刚重启。
- 当前会话目录视图主要为运行时内存视图，非完整持久索引。

## 7. 开发注意事项

- 渠道层主要负责平台适配与数据转换，不承载复杂业务策略。
- 路由、策略、Subagent 编排等逻辑应逐步收敛到统一 runtime。
- 新增 Discord 行为时必须补测试。
- 若同时启用 Control Plane 或 Web 控制台，建议继续保持默认 loopback 绑定，不要直接外放。

## 8. 关联文档

- 当前状态：`docs/integrations/DISCORD_INTEGRATION_SUMMARY.md`
- 总路线图：`docs/roadmap/MVP_ROADMAP.md`
- 当前阶段：`docs/phase/phase2.md`
- 当前重构清单：`docs/roadmap/FUANBOT_OPENCLAW_2_WEEK_REFACTOR_PLAN_20260306.md`
