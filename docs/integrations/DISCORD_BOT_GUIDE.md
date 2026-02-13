# Discord 接入指南（FuanBOT 当前实现）

最后更新：2026-02-13

本指南只覆盖仓库当前实现，不包含未来规划特性。

## 1. 功能范围

当前支持：
- Discord 文本消息接入。
- `/ask`、`/status`、`/reset` 三个 slash command。
- 出站文本分片发送。
- 基础 allowlist 控制。
- 可作为 Phase 1 目标改造成“默认 @ 触发”模式。

当前不支持：
- 真正的会话 reset。
- 复杂权限策略（pairing、分级权限）。
- 线程、反应、嵌入消息高级动作。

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
      "allowGuilds": [],
      "allowChannels": [],
      "allowFrom": [],
      "admins": [],
      "sync_commands": false
    }
  }
}
```

说明：
- `allowGuilds` 为空表示不限制服务器。
- `allowChannels` 为空表示不限制频道。
- `allowFrom` 为空表示不限制用户。
- 建议生产环境配置 allowlist，不要全开放。

Token 读取顺序：
- `channels.discord.token`
- `BOT_TOKEN` 环境变量
- `DISCORD_BOT_TOKEN` 环境变量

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
2. 转为 `InboundMessage` 写入 `MessageBus`。
3. `AgentLoop` 消费后生成回复。
4. 回复以 `OutboundMessage` 回到 `DiscordChannel.send`。

slash command 链路：
1. `/ask` 创建 pending future。
2. 入站消息携带 `reply_to`。
3. 出站消息按 `reply_to` 命中 pending 并返回 followup。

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

3. 普通消息无响应
- 检查频道权限。
- 检查是否被 allowlist 拦截。

## 7. 开发注意事项

- 渠道层不做业务决策，只做平台适配和数据转换。
- 访问控制逻辑应逐步收敛到统一策略引擎（后续阶段）。
- 新增 Discord 行为时必须补集成测试。

## 8. 与路线图对齐

本指南对应：
- 当前状态：`docs/integrations/DISCORD_INTEGRATION_SUMMARY.md`
- 总路线图：`docs/roadmap/MVP_ROADMAP.md`
- Phase 1 任务：`docs/phase/phase1.md`
