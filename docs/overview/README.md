# FuanAgent

FuanAgent 是一个轻量级个人 AI 助手框架，提供对话、工具调用、会话记忆、多渠道接入、定时任务和子任务能力。

当前版本重点：
- 提供稳定的本地与网关运行模式。
- 保留最小且可维护的核心模块。
- 已废弃并移除 MCP 工具链（`mcp_playwright`）。

## 1. 功能概览

已实现能力：
- Agent 对话循环与工具调用（多轮）。
- 文件工具：`read_file`、`write_file`、`edit_file`、`list_dir`。
- 命令工具：`exec`（含基础危险命令拦截）。
- 会话持久化（JSONL）。
- 记忆系统（长期记忆 + 每日记忆）。
- Skills 扫描与摘要注入。
- MessageBus + ChannelManager。
- Discord 渠道（文本消息 + `/ask`、`/reset`、`/status`）。
- Cron 静态定时任务。
- Heartbeat 运行状态日志。
- Subagent 后台任务（`spawn`）。

当前限制：
- `message` 工具仍为占位实现。
- Discord `/reset` 为占位提示，不会真实清理会话。

## 2. 环境要求

- Python: `>=3.11`
- 推荐在虚拟环境中运行。
- Windows / Linux 均可运行（当前仓库以 Windows 使用路径示例为主）。

## 3. 安装

```bash
python -m venv .venv
.venv\\Scripts\\activate
python -m pip install -U pip
python -m pip install -e .
```

开发依赖：

```bash
python -m pip install -e .[dev]
```

## 4. 快速开始

初始化默认配置：

```bash
fuanagent onboard
```

默认配置位置：
- `~/.fuanagent/config.json`

单次问答：

```bash
fuanagent agent -m 'What is 2+2?'
```

交互模式：

```bash
fuanagent agent
```

启动网关（消息总线 + 渠道）：

```bash
fuanagent gateway
```

## 5. 配置说明

配置模型定义见：`src/fuanagent/config/schema.py`。

最小示例：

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
      "apiKey": "",
      "apiBase": ""
    }
  },
  "channels": {
    "discord": {
      "enabled": false,
      "token": "",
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
    "enabled": false,
    "interval_seconds": 60
  }
}
```

字段说明：
- `agents.defaults.workspace`: 工作目录。
- `agents.defaults.model`: 默认模型名。
- `providers.openai.apiKey/apiBase`: LiteLLM 使用的上游凭据与地址。
- `channels.discord.*`: Discord 渠道开关与白名单控制。
- `cron.tasks[]`: 定时触发 prompt。
- `heartbeat.interval_seconds`: 心跳日志间隔。

兼容性说明：
- 旧配置中若仍包含 `mcp` 字段，加载时会被忽略，不会中断运行。

## 6. CLI 接口

入口：`src/fuanagent/cli/commands.py`

### 6.1 `fuanagent onboard`
- 作用：生成默认配置文件。

### 6.2 `fuanagent agent`
参数：
- `-m, --message`: 单次消息。
- `--config`: 指定配置文件路径。
- `--trace`: 开启实时 trace 日志。

### 6.3 `fuanagent gateway`
参数：
- `--config`: 指定配置文件路径。
- `--trace`: 开启 trace。

## 7. 内置工具接口

工具注册位置：`src/fuanagent/agent/loop.py`

当前工具：
- `read_file(path)`
- `write_file(path, content)`
- `edit_file(path, old_text, new_text, count?)`
- `list_dir(path='.', recursive=false, max_entries=200)`
- `exec(command, working_dir?, timeout_seconds?)`
- `message(content, channel?, chat_id?)`（占位）
- `spawn(task, label?, session_key?)`

说明：
- 所有文件类工具限制在 workspace 范围内。
- `exec` 工具有基础危险命令拦截，不等价于沙箱。

## 8. 核心模块与接口

### 8.1 Provider 抽象
文件：`src/fuanagent/providers/base.py`

- `LLMProvider.chat(messages, tools, model, max_tokens, temperature) -> LLMResponse`
- `LLMResponse` 包含：`content`、`tool_calls`、`finish_reason`、`usage`

默认实现：`LiteLLMProvider`（`src/fuanagent/providers/litellm_provider.py`）

### 8.2 消息总线
文件：`src/fuanagent/bus/events.py`, `src/fuanagent/bus/queue.py`

- `InboundMessage`: `channel/sender_id/chat_id/content/metadata`
- `OutboundMessage`: `channel/chat_id/content/reply_to/metadata`
- `MessageBus`: inbound/outbound 异步队列 + 订阅派发

### 8.3 会话与记忆
- 会话：`src/fuanagent/session/manager.py`
  - 存储目录：`~/.fuanagent/sessions`
  - 格式：每会话一个 JSONL
- 记忆：`src/fuanagent/agent/memory.py`
  - `workspace/memory/MEMORY.md`
  - `workspace/memory/YYYY-MM-DD.md`

### 8.4 调度与状态
- Cron：`src/fuanagent/cron/service.py`
- Heartbeat：`src/fuanagent/heartbeat/service.py`

## 9. Discord 使用

开启步骤：
1. 配置 `channels.discord.enabled=true`
2. 提供 `token`（或设置环境变量 `BOT_TOKEN` / `DISCORD_BOT_TOKEN`）
3. 可选配置 `allowGuilds/allowChannels/allowFrom`
4. 运行 `fuanagent gateway`

## 10. 日志与调试

- Trace 日志：`~/.fuanagent/logs/agent_trace.log`（`--trace` 开启）
- 建议排查顺序：
  1. 先验证 `fuanagent agent -m 'hello'`
  2. 再验证 `fuanagent gateway`
  3. 若 Discord 无响应，检查 token 与白名单

## 11. 测试

运行全部测试：

```bash
.venv\\Scripts\\python.exe -m pytest -q tests
```

## 12. 目录结构

```text
FuanBOT/
├── src/fuanagent/
│   ├── agent/
│   ├── bus/
│   ├── channels/
│   ├── cli/
│   ├── config/
│   ├── cron/
│   ├── heartbeat/
│   ├── providers/
│   └── session/
├── tests/
└── docs/
```

## 13. 变更说明（当前版本）

- 已移除 MCP 相关代码与测试：
  - 移除 `mcp_playwright` 工具
  - 移除 `src/fuanagent/mcp/` 模块
  - 移除配置中的 `mcp` 结构
- 旧配置中的 `mcp` 字段保持兼容忽略。
