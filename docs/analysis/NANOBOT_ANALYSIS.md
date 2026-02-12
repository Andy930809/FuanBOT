# Nanobot 项目深度分析报告

> **项目定位**：超轻量级个人AI助手框架（~4,000行代码）
> **分析日期**：2026-02-04
> **目标**：为FuanAgent项目提供完整的复刻参考

---

## 📋 目录

1. [项目概览](#1-项目概览)
2. [技术栈](#2-技术栈)
3. [核心架构设计](#3-核心架构设计)
4. [关键模块实现](#4-关键模块实现)
5. [技术亮点与设计模式](#5-技术亮点与设计模式)
6. [代码质量分析](#6-代码质量分析)

---

## 1. 项目概览

### 1.1 项目简介

**Nanobot** 是一个受 Clawdbot 启发的超轻量级个人AI助手框架，以极简的代码量实现了完整的Agent功能。

| 指标 | 数值 |
|------|------|
| 核心代码量 | ~4,000 行 |
| 相比Clawdbot | 小99% (430K+ → 4K) |
| Python版本要求 | ≥3.11 |
| License | MIT |
| 首次发布 | 2026-02-01 |

### 1.2 核心功能矩阵

| 功能模块 | 实现方式 | 复杂度 |
|---------|---------|--------|
| **Agent循环** | Tool Calling | ★★★☆☆ |
| **内置工具** | 文件/Shell/Web/消息 | ★★★★☆ |
| **Skills系统** | 增量加载 | ★★★☆☆ |
| **会话管理** | JSONL持久化 | ★★☆☆☆ |
| **记忆系统** | 长期+每日笔记 | ★★☆☆☆ |
| **消息总线** | 异步队列 | ★★★☆☆ |
| **多渠道** | Telegram/WhatsApp | ★★★★☆ |
| **子Agent** | 后台异步任务 | ★★★★☆ |
| **定时任务** | Cron表达式 | ★★★☆☆ |
| **LLM提供商** | LiteLLM统一接口 | ★★★☆☆ |

### 1.3 项目结构

```
nanobot/
├── agent/              # 🧠 核心Agent逻辑
│   ├── loop.py         #    Agent循环引擎 (338行)
│   ├── context.py      #    上下文构建 (220行)
│   ├── memory.py       #    记忆系统 (120行)
│   ├── skills.py       #    Skills加载器 (180行)
│   ├── subagent.py     #    子Agent管理 (250行)
│   └── tools/          #    工具实现
│       ├── base.py     #       Tool基类
│       ├── registry.py #       工具注册表
│       ├── filesystem.py
│       ├── shell.py
│       ├── web.py
│       ├── message.py
│       └── spawn.py
├── channels/           # 📱 聊天渠道
│   ├── base.py         #    基类抽象
│   ├── telegram.py     #    Telegram实现
│   ├── whatsapp.py     #    WhatsApp实现
│   └── manager.py      #    渠道管理器
├── bus/                # 🚌 消息路由
│   ├── events.py       #    消息定义
│   └── queue.py        #    异步队列
├── session/            # 💬 会话管理
│   └── manager.py      #    JSONL存储
├── providers/          # 🤖 LLM提供商
│   ├── base.py         #    Provider接口
│   └── litellm_provider.py
├── config/             # ⚙️ 配置管理
│   ├── schema.py       #    Pydantic模型
│   └── loader.py       #    配置加载器
├── cli/                # 🖥️ 命令行
│   └── commands.py     #    Typer CLI
├── cron/               # ⏰ 定时任务
├── heartbeat/          # 💓 心跳服务
└── skills/             # 🎯 内置技能集
```

---

## 2. 技术栈

### 2.1 核心依赖（pyproject.toml）

| 依赖包 | 版本 | 用途 |
|--------|------|------|
| **typer** | ≥0.9.0 | CLI框架 |
| **litellm** | ≥1.0.0 | LLM统一接口 |
| **pydantic** | ≥2.0.0 | 数据验证 |
| **pydantic-settings** | ≥2.0.0 | 配置管理 |
| **websockets** | ≥12.0 | WebSocket通信 |
| **websocke-client** | ≥1.6.0 | WebSocket客户端 |
| **httpx** | ≥0.25.0 | 异步HTTP |
| **loguru** | ≥0.7.0 | 日志 |
| **readability-lxml** | ≥0.8.0 | HTML内容提取 |
| **rich** | ≥13.0.0 | 终端美化 |
| **croniter** | ≥2.0.0 | Cron解析 |
| **python-telegram-bot** | ≥21.0 | Telegram Bot |

### 2.2 设计理念

1. **异步优先**：所有I/O使用 `asyncio`
2. **类型安全**：全面使用 `typing` 和 Pydantic
3. **模块化**：高内聚低耦合
4. **可扩展**：插件化工具和技能系统
5. **简洁性**：避免过度设计

---

## 3. 核心架构设计

### 3.1 整体架构图

```
┌─────────────────────────────────────────────────────────┐
│                     CLI / Gateway                       │
│  (commands.py: nanobot agent / nanobot gateway)         │
└────────────────────────┬────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        ▼                ▼                ▼
   ┌─────────┐     ┌─────────┐     ┌──────────┐
   │ Channel │     │ Channel │     │ Channel  │
   │Telegram │     │WhatsApp │     │   CLI    │
   └────┬────┘     └────┬────┘     └────┬─────┘
        │               │               │
        └───────────────┼───────────────┘
                        ▼
                 ┌──────────────┐
                 │  MessageBus  │  ← 消息总线
                 │ (inbound/    │
                 │  outbound)   │
                 └──────┬───────┘
                        │
                        ▼
                 ┌──────────────┐
                 │  AgentLoop   │  ← 核心处理引擎
                 └──────┬───────┘
                        │
          ┌─────────────┼─────────────┐
          │             │             │
          ▼             ▼             ▼
     ┌────────┐   ┌─────────┐   ┌─────────┐
     │ Context│   │ Session │   │ Memory  │
     │Builder │   │ Manager │   │  Store  │
     └────────┘   └─────────┘   └─────────┘
          │             │
          ▼             ▼
     ┌────────┐   ┌─────────┐
     │  Tools │   │  Skills │
     │Registry│   │  Loader │
     └────────┘   └─────────┘
          │
          ▼
     ┌─────────────────┐
     │ LLM (Provider)  │
     │  - OpenRouter   │
     │  - Anthropic    │
     │  - OpenAI       │
     │  - ...          │
     └─────────────────┘
```

### 3.2 消息流转

#### 入站流程

```python
# 用户发送消息 → Channel捕获 → MessageBus → AgentLoop处理
# 示例: Telegram用户发送"天气怎么样？"

1. TelegramChannel._on_message(msg)
   ↓ (构建InboundMessage)
2. bus.publish_inbound(InboundMessage)
   ↓ (进入队列)
3. AgentLoop.run() → consume_inbound()
   ↓ (消费消息)
4. _process_message(msg)
   ├─ 获取会话: sessions.get_or_create(session_key)
   ├─ 构建上下文: context.build_messages(history, current)
   ├─ Agent循环 (最多20次迭代):
   │  ├─ 调用LLM: provider.chat(messages, tools)
   │  ├─ 执行工具: tools.execute(name, args)
   │  └─ 更新上下文: add_tool_result(...)
   ├─ 保存会话: sessions.save(session)
   └─ 返回响应: OutboundMessage
5. bus.publish_outbound(OutboundMessage)
   ↓ (出站分发)
6. ChannelManager._dispatch_outbound()
   ↓ (路由到对应channel)
7. TelegramChannel.send(msg)
   ↓ (Telegram Bot API)
8. 用户收到回复
```

#### 出站流程

```python
# Agent生成响应 → MessageBus → Channel发送
OutboundMessage(channel, chat_id, content)
   ↓
MessageBus.outbound队列
   ↓
ChannelManager._dispatch_outbound()
   ↓ (根据channel字段路由)
channels[channel].send(msg)
   ↓
渠道Bot API调用
```

---

## 4. 关键模块实现

### 4.1 Agent Loop - 核心处理引擎

**文件**: `nanobot/agent/loop.py` (338行)

#### 核心职责

```python
class AgentLoop:
    """Agent循环负责处理消息并生成响应"""

    def __init__(self, bus, provider, workspace, model, max_iterations=20, ...):
        self.bus = bus              # 消息总线
        self.provider = provider    # LLM提供商
        self.workspace = workspace  # 工作目录
        self.max_iterations = max_iterations

        # 核心组件
        self.context = ContextBuilder(workspace)     # 上下文构建
        self.sessions = SessionManager(workspace)    # 会话管理
        self.tools = ToolRegistry()                 # 工具注册表
        self.subagents = SubagentManager(...)        # 子Agent管理

        # 注册默认工具
        self._register_default_tools()
```

#### 消息处理流程（关键代码）

```python
async def _process_message(self, msg: InboundMessage) -> OutboundMessage:
    """处理单条消息的完整流程"""

    # 1. 获取/创建会话
    session = self.sessions.get_or_create(msg.session_key)

    # 2. 构建消息列表（系统提示词 + 历史记录 + 当前消息）
    messages = self.context.build_messages(
        history=session.get_history(),
        current_message=msg.content,
        media=msg.media if msg.media else None,
    )

    # 3. Agent循环（最多max_iterations次迭代）
    iteration = 0
    final_content = None

    while iteration < self.max_iterations:
        iteration += 1

        # 3.1 调用LLM
        response = await self.provider.chat(
            messages=messages,
            tools=self.tools.get_definitions(),  # 传递工具定义
            model=self.model
        )

        # 3.2 处理工具调用
        if response.has_tool_calls:
            # 添加助手消息（带工具调用）
            tool_call_dicts = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": json.dumps(tc.arguments)
                    }
                }
                for tc in response.tool_calls
            ]
            messages = self.context.add_assistant_message(
                messages, response.content, tool_call_dicts
            )

            # 3.3 执行所有工具
            for tool_call in response.tool_calls:
                result = await self.tools.execute(
                    tool_call.name,
                    tool_call.arguments
                )
                messages = self.context.add_tool_result(
                    messages, tool_call.id, tool_call.name, result
                )
        else:
            # 无工具调用，对话结束
            final_content = response.content
            break

    # 4. 保存会话
    session.add_message("user", msg.content)
    session.add_message("assistant", final_content)
    self.sessions.save(session)

    # 5. 返回响应
    return OutboundMessage(
        channel=msg.channel,
        chat_id=msg.chat_id,
        content=final_content
    )
```

#### 设计要点

| 要点 | 实现方式 | 说明 |
|-----|---------|------|
| **上下文构建** | ContextBuilder | 系统提示词 + Bootstrap + 记忆 + Skills |
| **会话隔离** | session_key = f"{channel}:{chat_id}" | 每个会话独立 |
| **工具调用** | LLM函数调用 | 自动解析并执行 |
| **迭代限制** | max_iterations=20 | 防止无限循环 |
| **错误处理** | 工具执行返回错误字符串 | 不抛异常，让LLM继续 |

---

### 4.2 工具系统 (Tool System)

**文件目录**: `nanobot/agent/tools/`

#### 4.2.1 Tool基类

```python
from abc import ABC, abstractmethod

class Tool(ABC):
    """所有工具的抽象基类"""

    @property
    @abstractmethod
    def name(self) -> str:
        """工具名称"""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """工具描述（传递给LLM）"""
        pass

    @property
    @abstractmethod
    def parameters(self) -> dict[str, Any]:
        """JSON Schema格式的参数定义"""
        pass

    @abstractmethod
    async def execute(self, **kwargs: Any) -> str:
        """执行工具，返回字符串结果"""
        pass

    def validate_params(self, params: dict) -> list[str]:
        """参数验证（JSON Schema）"""
        # 完整的类型、范围、必填检查
        pass

    def to_schema(self) -> dict:
        """转换为OpenAI函数调用格式"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            }
        }
```

#### 4.2.2 工具注册表

```python
class ToolRegistry:
    """工具注册和管理"""

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """注册工具"""
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        """获取工具实例"""
        return self._tools.get(name)

    def get_definitions(self) -> list[dict]:
        """获取所有工具的OpenAI格式定义"""
        return [tool.to_schema() for tool in self._tools.values()]

    async def execute(self, name: str, params: dict) -> str:
        """执行工具（包含验证和错误处理）"""
        tool = self._tools.get(name)
        if not tool:
            return f"Error: Tool '{name}' not found"

        # 参数验证
        errors = tool.validate_params(params)
        if errors:
            return f"Error: Invalid parameters: {'; '.join(errors)}"

        try:
            return await tool.execute(**params)
        except Exception as e:
            return f"Error executing {name}: {str(e)}"
```

#### 4.2.3 内置工具实现

##### 1. 文件操作工具 (filesystem.py)

```python
class ReadFileTool(Tool):
    name = "read_file"
    description = "读取给定路径的文件内容"
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "要读取的文件路径"
            }
        },
        "required": ["path"]
    }

    async def execute(self, path: str, **kwargs) -> str:
        file_path = Path(path).expanduser()

        if not file_path.exists():
            return f"Error: File not found: {path}"

        if file_path.is_dir():
            return f"Error: {path} is a directory"

        return file_path.read_text(encoding="utf-8")

class WriteFileTool(Tool):
    name = "write_file"
    description = "写入内容到文件，自动创建父目录"
    parameters = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "content": {"type": "string"}
        },
        "required": ["path", "content"]
    }

    async def execute(self, path: str, content: str, **kwargs) -> str:
        file_path = Path(path).expanduser()
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return f"Wrote {len(content)} bytes to {path}"
```

##### 2. Shell执行工具 (shell.py) - 安全核心

```python
class ExecTool(Tool):
    name = "exec"
    description = "在指定目录执行shell命令"

    def __init__(
        self,
        timeout: int = 60,
        restrict_to_workspace: bool = False
    ):
        self.timeout = timeout
        self.restrict_to_workspace = restrict_to_workspace

        # 黑名单：危险命令模式
        self.deny_patterns = [
            r"\brm\s+-[rf]{1,2}\b",          # rm -rf
            r"\b(format|mkfs|diskpart)\b",   # 磁盘操作
            r"\b(shutdown|reboot)\b",        # 系统关机
            r":\(\)\s*\{.*\};\s*:",          # fork bomb
        ]

    def _guard_command(self, command: str, cwd: str) -> str | None:
        """安全检查"""

        # 1. 黑名单检测
        for pattern in self.deny_patterns:
            if re.search(pattern, command.lower()):
                return f"Error: Command blocked (dangerous pattern)"

        # 2. 工作区限制（可选）
        if self.restrict_to_workspace:
            if "..\\" in command or "../" in command:
                return "Error: Path traversal detected"
            # 验证路径是否在工作区内...

        return None

    async def execute(self, command: str, working_dir: str | None = None) -> str:
        cwd = working_dir or Path.cwd()

        # 安全检查
        guard_error = self._guard_command(command, cwd)
        if guard_error:
            return guard_error

        # 异步执行（带超时）
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self.timeout
            )
        except asyncio.TimeoutError:
            process.kill()
            return f"Error: Timeout after {self.timeout}s"

        # 组合输出（包含错误流和退出码）
        result = stdout.decode("utf-8", errors="replace")
        if stderr:
            result += f"\nSTDERR:\n{stderr.decode()}"

        if process.returncode != 0:
            result += f"\nExit code: {process.returncode}"

        # 截断超长输出
        if len(result) > 10000:
            result = result[:10000] + f"\n... (truncated)"

        return result
```

##### 3. Web工具 (web.py)

```python
class WebSearchTool(Tool):
    name = "web_search"
    description = "使用Brave Search API搜索网页"

    def __init__(self, api_key: str | None):
        self.api_key = api_key

    async def execute(self, query: str, count: int = 5) -> str:
        if not self.api_key:
            return "Error: Brave Search API key not configured"

        async with httpx.AsyncClient() as client:
            r = await client.get(
                "https://api.search.brave.com/res/v1/web/search",
                params={"q": query, "count": count},
                headers={"X-Subscription-Token": self.api_key},
                timeout=10.0
            )

        results = r.json()["web"]["results"]
        lines = [f"Results for: {query}\n"]

        for i, item in enumerate(results, 1):
            lines.append(f"{i}. {item['title']}")
            lines.append(f"   {item['url']}")
            if desc := item.get("description"):
                lines.append(f"   {desc}")

        return "\n".join(lines)

class WebFetchTool(Tool):
    name = "web_fetch"
    description = "获取URL并提取可读内容（HTML → Markdown）"

    async def execute(self, url: str, maxChars: int = 50000) -> str:
        from readability import Document

        # URL验证
        if not url.startswith(("http://", "https://")):
            return f"Error: Invalid URL protocol: {url}"

        # 获取内容
        async with httpx.AsyncClient(follow_redirects=True) as client:
            r = await client.get(url, timeout=30.0)

        # 内容提取
        if "text/html" in r.headers.get("content-type", ""):
            doc = Document(r.text)
            content = self._to_markdown(doc.summary())
            text = f"# {doc.title()}\n\n{content}"
        else:
            text = r.text

        # 截断
        if len(text) > maxChars:
            text = text[:maxChars]
            text += "\n... (truncated)"

        return text

    def _to_markdown(self, html: str) -> str:
        """HTML → Markdown转换"""
        # 转换链接、标题、列表等
        import re

        text = re.sub(
            r'<a\s+[^>]*href=["\']([^"\']+)["\'][^>]*>([\s\S]*?)</a>',
            lambda m: f'[{self._strip_tags(m[2])}]({m[1]})',
            html
        )
        text = re.sub(
            r'<h([1-6])[^>]*>([\s\S]*?)</h\1>',
            lambda m: f'\n{"#" * int(m[1])} {self._strip_tags(m[2])}\n',
            text
        )

        return self._strip_tags(text)
```

##### 4. Message工具 (message.py)

```python
class MessageTool(Tool):
    name = "message"
    description = "发送消息到用户"

    def __init__(
        self,
        send_callback: Callable[[OutboundMessage], Awaitable[None]],
        default_channel: str = "",
        default_chat_id: str = ""
    ):
        self._send_callback = send_callback
        self._default_channel = default_channel
        self._default_chat_id = default_chat_id

    def set_context(self, channel: str, chat_id: str):
        """设置当前渠道和会话（由AgentLoop调用）"""
        self._default_channel = channel
        self._default_chat_id = chat_id

    async def execute(
        self,
        content: str,
        channel: str | None = None,
        chat_id: str | None = None
    ) -> str:
        msg = OutboundMessage(
            channel=channel or self._default_channel,
            chat_id=chat_id or self._default_chat_id,
            content=content
        )

        await self._send_callback(msg)
        return f"Message sent to {msg.channel}:{msg.chat_id}"
```

##### 5. Spawn工具 (spawn.py)

```python
class SpawnTool(Tool):
    name = "spawn"
    description = "生成子Agent处理后台任务"

    def __init__(self, manager: "SubagentManager"):
        self._manager = manager
        self._origin_channel = "cli"
        self._origin_chat_id = "direct"

    def set_context(self, channel: str, chat_id: str):
        """设置结果通知的目标"""
        self._origin_channel = channel
        self._origin_chat_id = chat_id

    async def execute(
        self,
        task: str,
        label: str | None = None
    ) -> str:
        return await self._manager.spawn(
            task=task,
            label=label,
            origin_channel=self._origin_channel,
            origin_chat_id=self._origin_chat_id,
        )
```

#### 4.2.4 工具注册流程

```python
def _register_default_tools(self) -> None:
    # 1. 文件工具
    self.tools.register(ReadFileTool())
    self.tools.register(WriteFileTool())
    self.tools.register(EditFileTool())
    self.tools.register(ListDirTool())

    # 2. Shell工具（带安全配置）
    self.tools.register(ExecTool(
        working_dir=str(self.workspace),
        timeout=self.exec_config.timeout,
        restrict_to_workspace=self.exec_config.restrict_to_workspace,
    ))

    # 3. Web工具
    self.tools.register(WebSearchTool(api_key=self.brave_api_key))
    self.tools.register(WebFetchTool())

    # 4. Message工具（带回调）
    message_tool = MessageTool(send_callback=self.bus.publish_outbound)
    self.tools.register(message_tool)

    # 5. Spawn工具
    spawn_tool = SpawnTool(manager=self.subagents)
    self.tools.register(spawn_tool)
```

---

### 4.3 Skills系统

**文件**: `nanobot/agent/skills.py`

#### Skill结构

每个Skill是一个目录，包含：

```
skill-name/
├── SKILL.md                  # 必需：技能指令文件
│   ├── YAML Frontmatter      # 元数据
│   └── Markdown Body         # 指令内容
└── (可选资源)
    ├── scripts/              # 可执行脚本
    ├── references/           # 参考文档
    └── assets/               # 资产文件
```

#### SKILL.md格式

```markdown
---
name: weather
description: 获取当前天气和预报（无需API key）
homepage: https://wttr.in/:help
metadata: {
  "nanobot": {
    "emoji": "🌤️",
    "requires": {
      "bins": ["curl"]
    }
  }
}
---

# Weather Skill

使用 wttr.in API 获取天气信息。

## 语法

```bash
curl -s "wttr.in/London?format=3"
# 输出: London: ⛅️ +8°C
```

## 支持格式

详细格式:
```bash
curl wttr.in/London
```

紧凑格式:
```bash
curl wttr.in/London?format=3
```

仅温度:
```bash
curl wttr.in/London?format=%t
```
```

#### Skills Loader实现

```python
class SkillsLoader:
    """加载和管理Skills"""

    def __init__(self, workspace: Path, builtin_path: Path):
        self.workspace = workspace
        self.builtin_path = builtin_path  # nanobot/skills/

    def list_skills(self) -> list[dict]:
        """扫描并返回所有可用Skills"""
        skills = []

        # 1. 扫描用户自定义Skills（优先级高）
        user_skills_dir = self.workspace / "skills"
        if user_skills_dir.exists():
            skills.extend(self._scan_dir(user_skills_dir))

        # 2. 扫描内置Skills
        if self.builtin_path.exists():
            skills.extend(self._scan_dir(self.builtin_path))

        return skills

    def _scan_dir(self, dir_path: Path) -> list[dict]:
        """扫描目录中的Skills"""
        skills = []

        for skill_dir in dir_path.iterdir():
            if not skill_dir.is_dir():
                continue

            skill_file = skill_dir / "SKILL.md"
            if not skill_file.exists():
                continue

            # 解析frontmatter
            meta = self._parse_frontmatter(skill_file)

            # 检查依赖
            available = self._check_requirements(meta.get("requires", {}))

            skills.append({
                "name": meta.get("name"),
                "description": meta.get("description"),
                "location": str(skill_file),
                "available": available,
            })

        return skills

    def _parse_frontmatter(self, file_path: Path) -> dict:
        """解析YAML frontmatter"""
        content = file_path.read_text()

        if content.startswith("---"):
            _, meta_block, _ = content.split("---", 2)
            return yaml.safe_load(meta_block)

        return {}

    def _check_requirements(self, requires: dict) -> bool:
        """检查依赖是否满足"""
        import shutil
        import os

        # 检查二进制文件
        for binary in requires.get("bins", []):
            if not shutil.which(binary):
                return False

        # 检查环境变量
        for env_var in requires.get("env", []):
            if not os.environ.get(env_var):
                return False

        return True

    def load_skill(self, name: str) -> str | None:
        """加载Skill的完整内容"""
        skills = self.list_skills()

        # 查找匹配的skill
        for skill in skills:
            if skill["name"] == name:
                return Path(skill["location"]).read_text()

        return None

    def build_skills_summary(self) -> str:
        """构建XML格式的Skills摘要（用于系统提示词）"""
        skills = self.list_skills()

        lines = ["<skills>"]
        for skill in skills:
            lines.append(
                f'  <skill available="{str(skill["available"]).lower()}">'
            )
            lines.append(f"    <name>{skill['name']}</name>")
            lines.append(f"    <description>{skill['description']}</description>")
            lines.append(f"    <location>{skill['location']}</location>")
            lines.append("  </skill>")
        lines.append("</skills>")

        return "\n".join(lines)
```

#### 渐进式加载策略

```python
# 在ContextBuilder中

def build_system_prompt(self) -> str:
    parts = []

    # ... 身份、记忆等 ...

    # Level 1: Always-loaded skills（完整加载）
    always_skills = self.skills.get_always_skills()
    if always_skills:
        always_content = self.skills.load_skills_for_context(always_skills)
        parts.append(f"# Active Skills\n\n{always_content}")

    # Level 2: Available skills（仅摘要）
    skills_summary = self.skills.build_skills_summary()
    if skills_summary:
        parts.append(f"""# Skills

The following skills extend your capabilities.
Use `read_file` tool to load a skill's SKILL.md when needed.

{skills_summary}""")

    return "\n\n---\n\n".join(parts)
```

**设计优势**:

| 层级 | 加载时机 | 容量 | 示例 |
|-----|---------|------|------|
| **Level 1** | 总是加载（`always: true`） | <2K 词 | 核心workflow |
| **Level 2** | 需要时加载（摘要） | <100 词 | 所有可用skill |
| **Level 3** | 按需加载（文件） | <5K 词 | SKILL.md内容 |
| **Level 4** | 按需执行（脚本） | 无限制 | skill/scripts/* |

---

### 4.4 消息总线 (Message Bus)

**目录**: `nanobot/bus/`

#### 事件定义 (events.py)

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

@dataclass
class InboundMessage:
    """从渠道接收的消息"""
    channel: str                    # "telegram", "whatsapp", "cli"
    sender_id: str                  # 用户标识
    chat_id: str                    # 会话ID
    content: str                    # 消息内容
    timestamp: datetime = field(default_factory=datetime.now)
    media: list[str] = field(default_factory=list)  # 媒体文件路径
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def session_key(self) -> str:
        """会话唯一标识"""
        return f"{self.channel}:{self.chat_id}"

@dataclass
class OutboundMessage:
    """发送到渠道的消息"""
    channel: str
    chat_id: str
    content: str
    reply_to: str | None = None
    media: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
```

#### 异步队列 (queue.py)

```python
import asyncio
from typing import Callable, Awaitable

class MessageBus:
    """双向异步消息队列"""

    def __init__(self):
        # 入站：渠道 → Agent
        self.inbound: asyncio.Queue[InboundMessage] = asyncio.Queue()

        # 出站：Agent → 渠道
        self.outbound: asyncio.Queue[OutboundMessage] = asyncio.Queue()

        # 出站订阅者（可选的分发机制）
        self._outbound_subscribers: dict[str, list[Callable]] = {}

    # 入站操作
    async def publish_inbound(self, msg: InboundMessage) -> None:
        """发布入站消息"""
        await self.inbound.put(msg)

    async def consume_inbound(self) -> InboundMessage:
        """消费入站消息"""
        return await self.inbound.get()

    # 出站操作
    async def publish_outbound(self, msg: OutboundMessage) -> None:
        """发布出站消息"""
        await self.outbound.put(msg)

    async def consume_outbound(self) -> OutboundMessage:
        """消费出站消息"""
        return await self.outbound.get()

    # 订阅机制（未使用，预留接口）
    def subscribe_outbound(
        self,
        channel: str,
        callback: Callable[[OutboundMessage], Awaitable[None]]
    ) -> None:
        if channel not in self._outbound_subscribers:
            self._outbound_subscribers[channel] = []
        self._outbound_subscribers[channel].append(callback)
```

---

### 4.5 会话管理 (Session Management)

**文件**: `nanobot/session/manager.py`

#### Session模型

```python
@dataclass
class Session:
    key: str                                   # "telegram:123456"
    messages: list[dict[str, Any]]             # 消息历史
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    metadata: dict[str, Any] = field(default_factory=dict)

    def add_message(self, role: str, content: str, **kwargs) -> None:
        """添加消息到历史"""
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            **kwargs
        })
        self.updated_at = datetime.now()

    def get_history(self, max_messages: int = 50) -> list[dict]:
        """获取最近的消息历史（LLM格式）"""
        recent = self.messages[-max_messages:]
        return [
            {"role": m["role"], "content": m["content"]}
            for m in recent
        ]
```

#### SessionManager

```python
import json
from pathlib import Path

class SessionManager:
    """会话持久化管理器"""

    def __init__(self, workspace: Path):
        self.sessions_dir = Path.home() / ".nanobot" / "sessions"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

        self._cache: dict[str, Session] = {}  # 内存缓存

    def _get_session_path(self, key: str) -> Path:
        """获取会话文件路径（安全化文件名）"""
        safe_key = key.replace(":", "_").replace("/", "_")
        return self.sessions_dir / f"{safe_key}.jsonl"

    def load(self, key: str) -> Session | None:
        """从磁盘加载会话"""
        path = self._get_session_path(key)
        if not path.exists():
            return None

        messages = []
        metadata = {}

        with open(path) as f:
            for line in f:
                data = json.loads(line)

                if data.get("_type") == "metadata":
                    metadata = data
                else:
                    messages.append(data)

        return Session(
            key=key,
            messages=messages,
            **{
                "created_at": datetime.fromisoformat(metadata.get("created_at")),
                "updated_at": datetime.fromisoformat(metadata.get("updated_at")),
                "metadata": metadata.get("metadata", {}),
            } if metadata else {}
        )

    def get_or_create(self, key: str) -> Session:
        """获取或创建会话"""
        # 检查缓存
        if key in self._cache:
            return self._cache[key]

        # 从磁盘加载
        session = self.load(key)
        if session is None:
            session = Session(key=key)

        self._cache[key] = session
        return session

    def save(self, session: Session) -> None:
        """保存会话到磁盘（JSONL格式）"""
        path = self._get_session_path(session.key)

        with open(path, "w") as f:
            # 写入元数据
            f.write(json.dumps({
                "_type": "metadata",
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat(),
                "metadata": session.metadata,
            }) + "\n")

            # 写入所有消息
            for msg in session.messages:
                f.write(json.dumps(msg) + "\n")
```

#### JSONL格式示例

```jsonl
{"_type":"metadata","created_at":"2026-02-04T10:00:00","updated_at":"2026-02-04T10:30:00","metadata":{}}
{"role":"user","content":"Hello","timestamp":"2026-02-04T10:00:00"}
{"role":"assistant","content":"Hi there!","timestamp":"2026-02-04T10:00:05"}
{"role":"user","content":"What's 2+2?","timestamp":"2026-02-04T10:30:00"}
{"role":"assistant","content":"2+2 equals 4.","timestamp":"2026-02-04T10:30:02"}
```

---

### 4.6 LLM Provider

**文件**: `nanobot/providers/litellm_provider.py`

#### 统一接口

```python
@dataclass
class ToolCallRequest:
    id: str
    name: str
    arguments: dict[str, Any]

@dataclass
class LLMResponse:
    content: str | None
    tool_calls: list[ToolCallRequest] = field(default_factory=list)
    finish_reason: str = "stop"
    usage: dict[str, int] = field(default_factory=dict)

class LLMProvider(ABC):
    @abstractmethod
    async def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None,
        model: str,
        max_tokens: int,
        temperature: float
    ) -> LLMResponse:
        pass
```

#### LiteLLM实现

```python
import os
from litellm import acompletion

class LiteLLMProvider(LLMProvider):
    def __init__(
        self,
        api_key: str | None,
        api_base: str | None,
        default_model: str = "anthropic/claude-opus-4-5"
    ):
        self.api_key = api_key
        self.api_base = api_base
        self.default_model = default_model

        # 自动检测提供商类型
        self.is_openrouter = (
            (api_key and api_key.startswith("sk-or-")) or
            (api_base and "openrouter" in api_base)
        )
        self.is_vllm = bool(api_base) and not self.is_openrouter

        # 配置环境变量（LiteLLM通过环境变量识别提供商）
        if api_key:
            if self.is_openrouter:
                os.environ["OPENROUTER_API_KEY"] = api_key
            elif self.is_vllm:
                os.environ["OPENAI_API_KEY"] = api_key
            elif "anthropic" in default_model:
                os.environ.setdefault("ANTHROPIC_API_KEY", api_key)
            # ... 其他提供商

    async def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None,
        model: str,
        max_tokens: int = 8192,
        temperature: float = 0.7
    ) -> LLMResponse:
        model = model or self.default_model

        # 模型名称前缀处理
        if self.is_openrouter and not model.startswith("openrouter/"):
            model = f"openrouter/{model}"

        if self.is_vllm:
            model = f"hosted_vllm/{model}"

        # 构建请求参数
        kwargs = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        if self.api_base:
            kwargs["api_base"] = self.api_base

        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        # 调用LiteLLM
        response = await acompletion(**kwargs)
        return self._parse_response(response)

    def _parse_response(self, response) -> LLMResponse:
        """解析LiteLLM响应"""
        choice = response.choices[0]
        message = choice.message

        # 解析工具调用
        tool_calls = []
        if hasattr(message, "tool_calls") and message.tool_calls:
            for tc in message.tool_calls:
                args = tc.function.arguments
                if isinstance(args, str):
                    args = json.loads(args)

                tool_calls.append(ToolCallRequest(
                    id=tc.id,
                    name=tc.function.name,
                    arguments=args,
                ))

        # 解析token使用
        usage = {}
        if hasattr(response, "usage") and response.usage:
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }

        return LLMResponse(
            content=message.content,
            tool_calls=tool_calls,
            finish_reason=choice.finish_reason or "stop",
            usage=usage,
        )
```

#### 支持的提供商

| 提供商 | 模型前缀 | API Key格式 | 特色 |
|--------|---------|------------|------|
| **OpenRouter** | `openrouter/` | `sk-or-...` | 统一访问所有模型 |
| **Anthropic** | `anthropic/` | 直接配置 | Claude直连 |
| **OpenAI** | - | `sk-...` | GPT直连 |
| **Groq** | - | `gsk_...` | 免费Whisper转录 |
| **Gemini** | `gemini/` | AI Studio | Google模型 |
| **vLLM** | `hosted_vllm/` | 任意 | 本地模型 |

---

### 4.7 渠道集成 - Telegram

**文件**: `nanobot/channels/telegram.py`

#### 核心实现

```python
from python telegram_bot import (
    Application,
    MessageHandler,
    filters,
    Update
)
from telegram.ext import ContextTypes

class TelegramChannel(BaseChannel):
    name = "telegram"

    def __init__(self, config: TelegramConfig, bus: MessageBus):
        super().__init__(config, bus)
        self._app: Application | None = None

    async def start(self) -> None:
        self._running = True

        # 构建Application
        self._app = Application.builder().token(self.config.token).build()

        # 注册消息处理器
        self._app.add_handler(MessageHandler(
            (filters.TEXT | filters.PHOTO | filters.VOICE) & ~filters.COMMAND,
            self._on_message
        ))

        # 初始化并启动轮询
        await self._app.initialize()
        await self._app.start()
        await self._app.updater.start_polling(
            allowed_updates=["message"],
            drop_pending_updates=True
        )

        # 保持运行
        while self._running:
            await asyncio.sleep(1)

    async def _on_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        message = update.message
        user = update.effective_user

        # 构建用户标识（ID + 用户名，支持灵活白名单）
        sender_id = f"{user.id}|{user.username}" if user.username else str(user.id)

        # 提取内容
        content_parts = []
        if message.text:
            content_parts.append(message.text)

        # 处理媒体
        media_paths = []
        if message.photo:
            file = await self._app.bot.get_file(message.photo[-1].file_id)
            file_path = await self._download_media(file)
            media_paths.append(file_path)

        content = "\n".join(content_parts) or "[empty message]"

        # 转发到消息总线
        await self._handle_message(
            sender_id=sender_id,
            chat_id=str(message.chat_id),
            content=content,
            media=media_paths,
            metadata={
                "message_id": message.message_id,
                "user_id": user.id,
                "username": user.username,
            }
        )

    async def send(self, msg: OutboundMessage) -> None:
        """发送消息（Markdown → HTML转换）"""
        html_content = _markdown_to_telegram_html(msg.content)

        await self._app.bot.send_message(
            chat_id=int(msg.chat_id),
            text=html_content,
            parse_mode="HTML"
        )
```

#### Markdown转换器

```python
def _markdown_to_telegram_html(text: str) -> str:
    """将Markdown转换为Telegram安全的HTML"""
    import re

    # 保护代码块
    code_blocks = []
    text = re.sub(
        r'```[\w]*\n?([\s\S]*?)```',
        lambda m: _save_code_block(m, code_blocks),
        text
    )

    # 保护行内代码
    inline_codes = []
    text = re.sub(
        r'`([^`]+)`',
        lambda m: _save_inline_code(m, inline_codes),
        text
    )

    # 移除标题标记
    text = re.sub(r'^#{1,6}\s+(.+)$', r'\1', text, flags=re.MULTILINE)

    # 转义HTML特殊字符
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")

    # 转换链接
    text = re.sub(
        r'\[([^\]]+)\]\(([^)]+)\)',
        r'<a href="\2">\1</a>',
        text
    )

    # 转换粗体
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)

    # 转换斜体
    text = re.sub(r'(?<!\w)_([^_]+)_(?!\w)', r'<i>\1</i>', text)

    # 恢复代码
    for i, code in enumerate(inline_codes):
        escaped = code.replace("&", "&amp;").replace("<", "&lt;")
        text = text.replace(f"\x00IC{i}\x00", f"<code>{escaped}</code>")

    for i, code in enumerate(code_blocks):
        escaped = code.replace("&", "&amp;").replace("<", "&lt;")
        text = text.replace(f"\x00CB{i}\x00", f"<pre><code>{escaped}</code></pre>")

    return text
```

---

### 4.8 渠道集成 - WhatsApp

**文件**: `nanobot/channels/whatsapp.py`

**桥接服务**: `bridge/` (Node.js + Baileys)

#### 端到端流程

```
WhatsApp消息
    ↓
Baileys客户端 (Node.js)
    ↓
WebSocket广播 (ws://localhost:3001)
    ↓
Python WebSocket客户端
    ↓
WhatsAppChannel._handle_bridge_message()
    ↓
MessageBus → AgentLoop
    ↓
(处理完成)
    ↓
WhatsAppChannel.send()
    ↓
WebSocket发送到Bridge
    ↓
Baileys发送消息
```

#### Python端实现

```python
import websockets
import json

class WhatsAppChannel(BaseChannel):
    name = "whatsapp"

    async def start(self) -> None:
        bridge_url = self.config.bridge_url  # ws://localhost:3001

        while self._running:
            try:
                async with websockets.connect(bridge_url) as ws:
                    self._ws = ws
                    self._connected = True

                    # 监听Bridge消息
                    async for message in ws:
                        await self._handle_bridge_message(message)

            except Exception as e:
                logger.warning(f"Bridge error: {e}")
                await asyncio.sleep(5)  # 重连延迟

    async def _handle_bridge_message(self, raw: str):
        """处理来自Bridge的消息"""
        data = json.loads(raw)

        if data["type"] == "message":
            # 提取手机号作为chat_id
            chat_id = data["sender"].split("@")[0]

            await self._handle_message(
                sender_id=chat_id,
                chat_id=data["sender"],  # 完整JID用于回复
                content=data["content"],
                metadata={
                    "message_id": data["id"],
                    "is_group": data.get("is_group", False),
                }
            )

        elif data["type"] == "qr":
            logger.info("Scan QR code to link WhatsApp")

        elif data["type"] == "status":
            logger.info(f"WhatsApp status: {data['status']}")

    async def send(self, msg: OutboundMessage) -> None:
        """发送消息到WhatsApp"""
        payload = {
            "type": "send",
            "to": msg.chat_id,  # JID格式: number@s.whatsapp.net
            "text": msg.content
        }

        await self._ws.send(json.dumps(payload))
```

#### Node.js Bridge关键代码 (bridge/whatsapp.ts)

```typescript
import makeWASocket from '@whiskeysockets/baileys';
import { useMultiFileAuthState } from './auth';

export class WhatsAppClient {
  private sock: any;

  async connect() {
    // 加载认证状态
    const { state, saveCreds } = await useMultiFileAuthState(this.authDir);

    // 创建Socket
    this.sock = makeWASocket({
      auth: {
        creds: state.creds,
        keys: makeCacheableSignalKeyStore(state.keys, logger),
      },
      printQRInTerminal: true,
    });

    // 处理连接事件
    this.sock.ev.on('connection.update', (update) => {
      const { connection, qr } = update;

      if (qr) {
        this.options.onQR(qr);
      }

      if (connection === 'open') {
        this.options.onStatus('connected');
      }
    });

    // 保存认证
    this.sock.ev.on('creds.update', saveCreds);

    // 处理消息
    this.sock.ev.on('messages.upsert', async ({ messages }) => {
      for (const msg of messages) {
        if (msg.key.fromMe) continue;  // 跳过自己的消息

        const content = this.extractContent(msg);
        this.options.onMessage({
          id: msg.key.id,
          sender: msg.key.remoteJid,
          content,
        });
      }
    });
  }

  async sendMessage(to: string, text: string) {
    await this.sock.sendMessage(to, { text });
  }
}
```

---

### 4.9 渠道管理器

**文件**: `nanobot/channels/manager.py`

```python
class ChannelManager:
    """协调所有渠道的启动和消息分发"""

    def __init__(self, config: Config, bus: MessageBus):
        self.config = config
        self.bus = bus
        self.channels: dict[str, BaseChannel] = {}
        self._dispatch_task: asyncio.Task | None = None

        self._init_channels()

    def _init_channels(self):
        """根据配置初始化渠道"""

        # Telegram
        if self.config.channels.telegram.enabled:
            from nanobot.channels.telegram import TelegramChannel
            self.channels["telegram"] = TelegramChannel(
                self.config.channels.telegram,
                self.bus,
                groq_api_key=self.config.providers.groq.api_key,
            )

        # WhatsApp
        if self.config.channels.whatsapp.enabled:
            from nanobot.channels.whatsapp import WhatsAppChannel
            self.channels["whatsapp"] = WhatsAppChannel(
                self.config.channels.whatsapp,
                self.bus
            )

    async def start_all(self):
        """启动所有渠道 + 出站分发器"""

        # 启动出站分发器（后台任务）
        self._dispatch_task = asyncio.create_task(self._dispatch_outbound())

        # 启动所有渠道
        tasks = [
            asyncio.create_task(channel.start())
            for channel in self.channels.values()
        ]

        await asyncio.gather(*tasks, return_exceptions=True)

    async def _dispatch_outbound(self):
        """分发出站消息到对应渠道"""
        while True:
            try:
                # 从总线消费出站消息
                msg = await asyncio.wait_for(
                    self.bus.consume_outbound(),
                    timeout=1.0
                )

                # 路由到对应channel
                channel = self.channels.get(msg.channel)
                if channel:
                    await channel.send(msg)
                else:
                    logger.warning(f"Unknown channel: {msg.channel}")

            except asyncio.TimeoutError:
                continue
```

---

### 4.10 上下文构建器

**文件**: `nanobot/agent/context.py`

#### 系统提示词构建

```python
class ContextBuilder:
    """构建Agent上下文（系统提示词 + 历史 + 当前消息）"""

    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.memory = MemoryStore(workspace)
        self.skills = SkillsLoader(workspace, builtin_path=...)

    def build_system_prompt(self) -> str:
        """构建完整的系统提示词"""
        parts = []

        # 1. 核心身份
        parts.append(self._get_identity())

        # 2. Bootstrap文件
        parts.append(self._load_bootstrap_files())

        # 3. 记忆上下文
        memory = self.memory.get_memory_context()
        if memory:
            parts.append(f"# Memory\n\n{memory}")

        # 4. Always-loaded skills
        always_skills = self.skills.get_always_skills()
        if always_skills:
            always_content = self.skills.load_skills_for_context(always_skills)
            parts.append(f"# Active Skills\n\n{always_content}")

        # 5. Available skills（摘要）
        skills_summary = self.skills.build_skills_summary()
        if skills_summary:
            parts.append(f"# Skills\n\n{skills_summary}")

        return "\n\n---\n\n".join(parts)

    def _get_identity(self) -> str:
        """核心身份定义"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return f"""# nanobot

You are an AI assistant named nanobot.
Current time: {now}
Workspace: {self.workspace}

## Available Tools

**File Operations**
- read_file(path): Read file contents
- write_file(path, content): Write content to file
- edit_file(path, old_text, new_text): Edit file
- list_dir(path): List directory contents

**Shell Execution**
- exec(command): Execute shell command (with safety guards)

**Web**
- web_search(query): Search the web using Brave Search API
- web_fetch(url): Fetch and extract readable content from URL

**Communication**
- message(content): Send a message to the user

**Task Delegation**
- spawn(task, label): Spawn a subagent for background tasks

## Rules

1. Be helpful, concise, and accurate.
2. Use tools when needed to accomplish user requests.
3. Think step-by-step for complex tasks.
4. Learn from skills when available.
"""

    def _load_bootstrap_files(self) -> str:
        """加载Bootstrap文件（用户自定义知识）"""
        bootstrap_dir = self.workspace

        parts = []
        for file in ["AGENTS.md", "SOUL.md", "USER.md", "TOOLS.md"]:
            path = bootstrap_dir / file
            if path.exists():
                content = path.read_text()
                parts.append(f"## {file}\n\n{content}")

        return "\n\n".join(parts)

    def build_messages(
        self,
        history: list[dict],
        current_message: str,
        media: list[str] | None = None
    ) -> list[dict]:
        """构建完整的消息列表"""
        messages = []

        # 系统提示词
        messages.append({
            "role": "system",
            "content": self.build_system_prompt(),
        })

        # 历史消息
        messages.extend(history)

        # 当前消息（支持多模态）
        if media:
            # 构建多模态消息
            content = self._build_user_content(current_message, media)
        else:
            content = current_message

        messages.append({
            "role": "user",
            "content": content,
        })

        return messages

    def add_assistant_message(
        self,
        messages: list[dict],
        content: str | None,
        tool_calls: list[dict]
    ) -> list[dict]:
        """添加助手消息（含工具调用）"""
        messages.append({
            "role": "assistant",
            "content": content,
            "tool_calls": tool_calls,
        })
        return messages

    def add_tool_result(
        self,
        messages: list[dict],
        tool_call_id: str,
        tool_name: str,
        result: str
    ) -> list[dict]:
        """添加工具执行结果"""
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": result,
        })
        return messages
```

---

### 4.11 记忆系统

**文件**: `nanobot/agent/memory.py`

#### 双层记忆架构

```python
from pathlib import Path
from datetime import datetime

class MemoryStore:
    """双层记忆系统：长期记忆 + 每日笔记"""

    def __init__(self, workspace: Path):
        self.memory_dir = workspace / "memory"
        self.memory_dir.mkdir(parents=True, exist_ok=True)

        self.memory_file = self.memory_dir / "MEMORY.md"

    # --- 每日笔记 ---

    def get_today_file(self) -> Path:
        """获取今天的笔记文件"""
        today = datetime.now().strftime("%Y-%m-%d")
        return self.memory_dir / f"{today}.md"

    def read_today(self) -> str:
        """读取今天的笔记"""
        path = self.get_today_file()
        return path.read_text() if path.exists() else ""

    def append_today(self, content: str) -> None:
        """追加内容到今天的笔记"""
        path = self.get_today_file()
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"\n{content}")

    # --- 长期记忆 ---

    def read_long_term(self) -> str:
        """读取长期记忆"""
        return self.memory_file.read_text() if self.memory_file.exists() else ""

    def write_long_term(self, content: str) -> None:
        """写入长期记忆"""
        self.memory_file.write_text(content, encoding="utf-8")

    # --- 记忆上下文 ---

    def get_memory_context(self) -> str:
        """构建记忆上下文（用于系统提示词）"""
        parts = []

        # 长期记忆
        long_term = self.read_long_term()
        if long_term:
            parts.append("## Long-term Memory\n" + long_term)

        # 今天笔记
        today = self.read_today()
        if today:
            parts.append("## Today's Notes\n" + today)

        return "\n\n".join(parts)
```

#### Memory文件结构

```
~/.nanobot/workspace/memory/
├── MEMORY.md           # 长期记忆
├── 2026-02-01.md       # 每日笔记
├── 2026-02-02.md
├── 2026-02-03.md
└── 2026-02-04.md
```

---

### 4.12 子Agent系统 (Subagent)

**文件**: `nanobot/agent/subagent.py`

#### 设计理念

子Agent是**轻量级的独立Agent实例**，用于：
- 处理复杂或耗时的任务
- 并行执行多个独立任务
- 隔离上下文，避免主Agent上下文膨胀

#### SubagentManager

```python
import asyncio
import uuid
from nanobot.bus.events import InboundMessage

class SubagentManager:
    """管理后台子Agent"""

    def __init__(
        self,
        provider: LLMProvider,
        workspace: Path,
        bus: MessageBus,
        model: str,
        brave_api_key: str | None,
        exec_config: "ExecToolConfig",
    ):
        self.provider = provider
        self.workspace = workspace
        self.bus = bus
        self.model = model
        self.brave_api_key = brave_api_key
        self.exec_config = exec_config

        self._running_tasks: dict[str, asyncio.Task] = {}

    async def spawn(
        self,
        task: str,
        label: str | None,
        origin_channel: str,
        origin_chat_id: str,
    ) -> str:
        """生成子Agent"""
        task_id = str(uuid.uuid4())[:8]

        # 创建后台任务
        bg_task = asyncio.create_task(
            self._run_subagent(task_id, task, label, origin_channel, origin_chat_id)
        )

        self._running_tasks[task_id] = bg_task

        return f"Subagent [{label}] started (id: {task_id}). I'll notify you when it completes."

    async def _run_subagent(
        self,
        task_id: str,
        task: str,
        label: str | None,
        origin_channel: str,
        origin_chat_id: str,
    ):
        """运行子Agent"""
        try:
            # 1. 构建受限工具集（无message、spawn）
            tools = ToolRegistry()
            tools.register(ReadFileTool())
            tools.register(WriteFileTool())
            tools.register(ExecTool(...))
            tools.register(WebSearchTool(api_key=self.brave_api_key))
            tools.register(WebFetchTool())

            # 2. 构建专注的系统提示词
            system_prompt = f"""# Subagent

You are a subagent spawned to complete a specific task.

## Your Task
{task}

## Rules
1. Stay focused - complete only the assigned task
2. Your final response will be reported back to the main agent
3. Do not initiate conversations or take on side tasks
4. Be concise but informative
"""

            # 3. Agent循环（最多15次迭代）
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": task},
            ]

            iteration = 0
            final_result = None

            while iteration < 15:
                iteration += 1

                response = await self.provider.chat(
                    messages=messages,
                    tools=tools.get_definitions(),
                    model=self.model
                )

                if response.has_tool_calls:
                    # 处理工具调用
                    tool_call_dicts = [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.name,
                                "arguments": json.dumps(tc.arguments)
                            }
                        }
                        for tc in response.tool_calls
                    ]
                    messages.append({
                        "role": "assistant",
                        "content": response.content,
                        "tool_calls": tool_call_dicts
                    })

                    for tool_call in response.tool_calls:
                        result = await tools.execute(tool_call.name, tool_call.arguments)
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": result,
                        })
                else:
                    final_result = response.content
                    break

            # 4. 宣布结果
            await self._announce_result(
                task_id,
                label or task_id,
                task,
                final_result,
                origin_channel,
                origin_chat_id,
                "ok"
            )

        except Exception as e:
            # 错误处理
            await self._announce_result(
                task_id,
                label,
                task,
                f"Error: {str(e)}",
                origin_channel,
                origin_chat_id,
                "error"
            )

    async def _announce_result(
        self,
        task_id: str,
        label: str,
        task: str,
        result: str,
        origin_channel: str,
        origin_chat_id: str,
        status: str,
    ):
        """通过消息总线通知主Agent"""
        status_text = "completed successfully" if status == "ok" else "failed"

        announce_content = f"""[Subagent '{label}' {status_text}]

Task: {task}

Result:
{result}

Summarize this naturally for the user. Keep it brief (1-2 sentences)."""

        # 发送系统消息
        msg = InboundMessage(
            channel="system",
            sender_id="subagent",
            chat_id=f"{origin_channel}:{origin_chat_id}",
            content=announce_content,
        )

        await self.bus.publish_inbound(msg)
```

---

## 5. 技术亮点与设计模式

### 5.1 架构模式

| 模式 | 应用场景 | 实现 |
|-----|---------|------|
| **消息总线模式** | 渠道 ↔ Agent解耦 | `MessageBus` (asyncio.Queue) |
| **工具注册表模式** | 动态工具管理 | `ToolRegistry` |
| **会话管理模式** | 对话状态持久化 | `SessionManager` (JSONL) |
| **渐进式加载** | Skills按需加载 | ContextBuilder分层加载 |
| **插件化** | 渠道扩展 | `BaseChannel` 抽象 |

### 5.2 设计原则

1. **单一职责**：每个类专注于一个功能
2. **开闭原则**：对扩展开放（新增工具/Skills），对修改关闭
3. **依赖注入**：通过构造函数注入依赖（bus, provider）
4. **接口隔离**：清晰定义抽象接口（LLMProvider, Tool, BaseChannel）

### 5.3 安全机制

#### Shell执行安全

```python
# 多层防护
1. 黑名单过滤（deny_patterns）
2. 白名单模式（可选）
3. 工作区限制（restrict_to_workspace）
4. 超时保护（timeout=60s）
5. 路径遍历检测（../）
```

#### Web请求安全

```python
# 深度限制
1. URL协议验证（仅http/https）
2. 重定向次数限制（MAX_REDIRECTS=5）
3. 超时控制（timeout=30s）
4. 内容长度截断（maxChars=50K）
```

#### 渠道访问控制

```python
# 白名单机制
def is_allowed(self, sender_id: str) -> bool:
    allow_list = self.config.allow_from
    return not allow_list or sender_id in allow_list
```

### 5.4 性能优化

1. **异步并发**：所有I/O使用 `asyncio`
2. **会话缓存**：`SessionManager` 维护内存缓存
3. **渐进式加载**：Skills摘要 <100词，内容 <5K词
4. **输出截断**：Shell 10K，Web 50K
5. **连接池**：httpx默认使用连接池

### 5.5 可观测性

```python
# 日志记录（loguru）
logger.info(f"Processing message from {msg.channel}:{msg.sender_id}")
logger.debug(f"Executing tool: {tool_call.name}")
logger.warning(f"Unknown channel: {msg.channel}")
logger.error(f"Error processing message: {e}")

# Token使用统计
if response.usage:
    logger.info(f"Tokens: {response.usage['total_tokens']}")
```

---

## 6. 代码质量分析

### 6.1 优势

| 指标 | 评分 | 说明 |
|-----|------|------|
| **可读性** | ★★★★★ | 清晰命名、模块划分 |
| **可维护性** | ★★★★★ | 高内聚低耦合 |
| **可扩展性** | ★★★★★ | 插件化工具、Skills |
| **类型安全** | ★★★★★ | 全面类型注解 |
| **文档完整度** | ★★★★☆ | README详细，代码注释较少 |

### 6.2 技术债务

1. **测试覆盖率**：未发现测试文件
2. **错误处理**：部分场景使用字符串返回异常
3. **代码注释**：关键逻辑缺少注释说明
4. **配置管理**：环境变量优先级未完全文档化

### 6.3 最佳实践遵循

| 实践 | 遵循度 |
|-----|--------|
| **PEP 8** | ✅ 完全遵循 |
| **类型注解** | ✅ 全面使用 |
| **异步编程** | ✅ I/O全部异步 |
| **数据验证** | ✅ Pydantic + JSON Schema |
| **日志规范** | ✅ 用loguru |

---

## 7. 关键技术决策

### 7.1 为何选择LiteLLM？

**决策**：使用 `litellm` 统一LLM接口

**理由**：
- 支持数十种提供商
- 统一的API调用方式
- 自动处理认证和重试
- 社区活跃，维护良好

**对比替代方案**：
| 方案 | 优势 | 劣势 |
|-----|------|------|
| **LiteLLM** | 统一接口、多提供商 | 依赖外部库 |
| **直接API调用** | 性能最优、零依赖 | 需适配各提供商 |

### 7.2 为何使用JSONL存储会话？

**决策**：使用JSONL而非JSON/SQLite

**理由**：
- **可读**：每行一个对象，人类可读
- **可追加**：写性能优于JSON（无需重写整个文件）
- **行加载**：可按需读取最近行
- **简单**：无需额外数据库依赖

**对比**：
| 格式 | 写性能 | 读性能 | 可读性 |
|-----|--------|--------|--------|
| **JSONL** | O(1) 追加 | O(N) | ✅ 高 |
| **JSON** | O(N) 重写 | O(1) | ✅ 高 |
| SQLite | O(1) 追加 | O(1) SQL | ❌ 低 |

### 7.3 为何使用MessageBus而非直接调用？

**决策**：通过异步队列解耦渠道和Agent

**理由**：
- **解耦**：渠道代码不依赖Agent实现
- **并发**：支持多渠道并行
- **缓冲**：天然背压控制

---

## 8. 部署与运维

### 8.1 配置管理

**配置文件**：`~/.nanobot/config.json`

```json
{
  "agents": {
    "defaults": {
      "model": "anthropic/claude-opus-4-5",
      "workspace": "~/.nanobot/workspace",
      "maxToolIterations": 20
    }
  },
  "providers": {
    "openrouter": {
      "apiKey": "sk-or-v1-xxx"
    },
    "groq": {
      "apiKey": "gsk_xxx"
    }
  },
  "channels": {
    "telegram": {
      "enabled": true,
      "token": " bot_token",
      "allowFrom": ["user_id|username"]
    }
  },
  "tools": {
    "web": {
      "search": {
        "apiKey": "BSA-xxx"
      }
    },
    "exec": {
      "timeout": 60,
      "restrictToWorkspace": false
    }
  }
}
```

### 8.2 快速部署

```bash
# 1. 安装
pip install nanobot-ai

# 2. 初始化
nanobot onboard

# 3. 配置API密钥
vim ~/.nanobot/config.json

# 4. 运行
nanobot agent -m "Hello"
nanobot gateway  # 启动后台服务
```

### 8.3 Docker部署

```dockerfile
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

# 安装依赖
COPY pyproject.toml ./
RUN uv pip install --system .

# 复制代码
COPY nanobot/ nanobot/

# 创建配置目录
RUN mkdir -p /root/.nanobot

EXPOSE 18790

ENTRYPOINT ["nanobot"]
CMD ["status"]
```

---

## 9. 总结与建议

### 9.1 项目优势

1. **极简轻量**：4000行实现完整功能
2. **架构清晰**：模块化、高内聚低耦合
3. **易扩展**：插件化工具、Skills系统
4. **生产就绪**：多渠道、会话管理、安全防护

### 9.2 复刻建议

**分阶段实现**（推荐）：

1. **Phase 1**：配置系统 + 基础工具（read/write/exec）+ 简单Agent循环
2. **Phase 2**：完整工具集 + Skills系统 + 会话管理 + 记忆
3. **Phase 3**：消息总线 + Telegram渠道 + Gateway
4. **Phase 4**：子Agent + WhatsApp Bridge + Cron/Heartbeat

**技术栈建议**：

- **Python**: ≥3.11 (异步特性)
- **LLM**: LiteLLM（统一接口）
- **数据库**: JSONL（会话）+ Markdown（记忆）
- **渠道**: Telegram Bot API（优先） + WhatsApp Baileys（可选）
- **CLI**: Typer + Rich

**架构简化**（MVP）：

- 暂时忽略WhatsApp（Node.js桥接复杂）
- 优先实现单渠道（Telegram）
- Skills系统简化为固定加载

### 9.3 潜在改进

1. **增加测试**：单元测试 + 集成测试
2. **数据库迁移**：JSONL → SQLite（规模化后）
3. **Web管理界面**：监控和管理会话
4. **多模态**：图片输入（目前仅支持输出）
5. **向量检索**：增强记忆系统（RAG）

---

**报告完成日期**：2026-02-04
**分析版本**：nanobot v0.1.3.post3
**分析者**：AI Assistant

---

## 附录A：关键文件索引

| 功能 | 文件路径 | 行数 |
|-----|---------|------|
| Agent循环 | `nanobot/agent/loop.py` | 338 |
| 上下文构建 | `nanobot/agent/context.py` | 220 |
| 记忆系统 | `nanobot/agent/memory.py` | 120 |
| Skills加载 | `nanobot/agent/skills.py` | 180 |
| 子Agent | `nanobot/agent/subagent.py` | 250 |
| 工具基类 | `nanobot/agent/tools/base.py` | 100 |
| 工具注册表 | `nanobot/agent/tools/registry.py` | 80 |
| 文件工具 | `nanobot/agent/tools/filesystem.py` | 150 |
| Shell工具 | `nanobot/agent/tools/shell.py` | 200 |
| Web工具 | `nanobot/agent/tools/web.py` | 180 |
| 消息工具 | `nanobot/agent/tools/message.py` | 60 |
| 消息事件 | `nanobot/bus/events.py` | 30 |
| 消息队列 | `nanobot/bus/queue.py` | 50 |
| 会话管理 | `nanobot/session/manager.py` | 150 |
| Provider接口 | `nanobot/providers/base.py` | 50 |
| LiteLLM Provider | `nanobot/providers/litellm_provider.py` | 180 |
| 配置Schema | `nanobot/config/schema.py` | 127 |
| 配置加载 | `nanobot/config/loader.py` | 80 |
| 渠道基类 | `nanobot/channels/base.py` | 80 |
| Telegram渠道 | `nanobot/channels/telegram.py` | 250 |
| WhatsApp渠道 | `nanobot/channels/whatsapp.py` | 150 |
| 渠道管理器 | `nanobot/channels/manager.py` | 100 |
| CLI命令 | `nanobot/cli/commands.py` | 450 |

---

## 附录B：API参考

### MessageBus

```python
# 发布/消费入站消息
await bus.publish_inbound(InboundMessage(...))
msg = await bus.consume_inbound()

# 发布/消费出站消息
await bus.publish_outbound(OutboundMessage(...))
msg = await bus.consume_outbound()
```

### Tool

```python
# 实现新工具
class MyTool(Tool):
    name = "my_tool"
    description = "My custom tool"
    parameters = {...}

    async def execute(self, **kwargs) -> str:
        # 实现逻辑
        return "result"

# 注册工具
agent_loop.tools.register(MyTool())
```

### Skill

```markdown
---
name: my-skill
description: My custom skill
metadata: {"nanobot":{"emoji":"🎯"}}
---

# My Skill

Instructions for using this skill.
```

---

**END OF REPORT**
