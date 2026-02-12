# FuanAgent - MVP实现路线图

> **目标**：完全复刻Nanobot的核心功能
> **策略**：分阶段按功能模块实现
> **预计周期**：9周（可并行调整）

---

## 📋 目录

1. [实施总览](#实施总览)
2. [Phase 1 - 基础框架 (Week 1-2)](#phase-1---基础框架)
3. [Phase 2 - 核心Agent功能 (Week 3-5)](#phase-2---核心agent功能)
4. [Phase 3 - 渠道集成 (Week 6-7)](#phase-3---渠道集成)
5. [Phase 4 - 高级特性 (Week 8-9)](#phase-4---高级特性)
6. [技术规范](#技术规范)
7. [测试策略](#测试策略)
8. [风险与应对](#风险与应对)

---

## 实施总览

### 项目架构图（FuanAgent目标）

```
FuanAgent/
├── src/
│   └── fuanagent/          # 核心包
│       ├── agent/          # Agent核心
│       ├── providers/      # LLM提供商
│       ├── config/         # 配置管理
│       └── cli/            # 命令行
├── tests/                  # 测试
├── docs/                   # 文档
│   ├── overview/
│   ├── roadmap/
│   ├── analysis/
│   ├── integrations/
│   └── phase/
└── pyproject.toml
```

### 功能优先级矩阵

| 功能 | 重要性 | 紧急性 | 实施阶段 |
|-----|--------|--------|---------|
| **Agent循环** | 🔴 高 | 🔴 高 | Phase 1 |
| **LLM集成** | 🔴 高 | 🔴 高 | Phase 1 |
| **基础工具** | 🔴 高 | 🔴 高 | Phase 1 |
| **配置系统** | 🔴 高 | 🟡 中 | Phase 1 |
| **会话管理** | 🔴 高 | 🟡 中 | Phase 2 |
| **完整工具集** | 🟡 中 | 🟡 中 | Phase 2 |
| **Skills系统** | 🟡 中 | 🟢 低 | Phase 2 |
| **记忆系统** | 🟡 中 | 🟢 低 | Phase 2 |
| **消息总线** | 🟡 中 | 🟡 中 | Phase 3 |
| **Telegram渠道** | 🟡 中 | 🟡 中 | Phase 3 |
| **子Agent系统** | 🟢 低 | 🟢 低 | Phase 4 |
| **WhatsApp渠道** | 🟢 低 | 🟢 低 | Phase 4 |
| **Cron/Heartbeat** | 🟢 低 | 🟢 低 | Phase 4 |

### 开发原则

1. **简洁至上**：避免过度设计，保持代码简洁
2. **渐进增强**：先完成MVP，再逐步添加功能
3. **测试驱动**：核心功能必须有测试覆盖
4. **文档同步**：代码和文档同步更新

---

## Phase 1 - 基础框架

**周期**：2周
**目标**：建立可运行的Agent基础

### Week 1: 项目初始化 + 核心组件

#### Day 1-2: 项目结构搭建

**任务清单**：

- [ ] 创建项目目录结构
- [ ] 配置 `pyproject.toml`（依赖管理）
- [ ] 设置 `pytest` 测试框架
- [ ] 配置 `ruff` 代码规范
- [ ] 创建 `README.md`（项目描述）

**实现细节**：

```toml
# pyproject.toml
[project]
name = "fuanagent"
version = "0.1.0"
description = "A lightweight personal AI assistant"
requires-python = ">=3.11"
license = {text = "MIT"}

dependencies = [
    "typer>=0.9.0",
    "litellm>=1.0.0",
    "pydantic>=2.0.0",
    "pydantic-settings>=2.0.0",
    "loguru>=0.7.0",
    "rich>=13.0.0",
]
```

```bash
# 目录结构
fuanagent/
├── fuanagent/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   ├── schema.py
│   │   └── loader.py
│   └── cli/
│       └── commands.py
├── tests/
│   ├── __init__.py
│   ├── test_config.py
│   └── conftest.py
├── pyproject.toml
└── README.md
```

#### Day 3-4: 配置系统

**目标**：实现配置加载和管理

**核心文件**：

```python
# fuanagent/config/schema.py
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings
from pathlib import Path

class AgentDefaults(BaseModel):
    workspace: str = "~/.fuanagent/workspace"
    model: str = "openai/gpt-4o"
    max_tokens: int = 8192
    temperature: float = 0.7
    max_tool_iterations: int = 20

class ProvidersConfig(BaseModel):
    openai: ProviderConfig = Field(default_factory=ProviderConfig)
    anthropic: ProviderConfig = Field(default_factory=ProviderConfig)
    openrouter: ProviderConfig = Field(default_factory=ProviderConfig)

class Config(BaseSettings):
    agents: AgentsConfig = Field(default_factory=AgentsConfig)
    providers: ProvidersConfig = Field(default_factory=ProvidersConfig)

    class Config:
        env_prefix = "FUANAGENT_"
        env_nested_delimiter = "__"
```

**测试用例**：

```python
# tests/test_config.py
import pytest
from fuanagent.config.loader import load_config
from pathlib import Path
import tempfile
import json

def test_load_default_config():
    config = load_config()
    assert config.agents.defaults.model == "openai/gpt-4o"
    assert config.agents.defaults.max_tokens == 8192

def test_load_custom_config():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json') as f:
        json.dumps({
            "agents": {
                "defaults": {
                    "model": "anthropic/claude-3-opus"
                }
            }
        }, f)

        config = load_config(f.name)
        assert config.agents.defaults.model == "anthropic/claude-3-opus"
```

#### Day 5: LLM Provider抽象

**目标**：定义LLM调用接口，实现LiteLLM集成

**核心接口**：

```python
# fuanagent/providers/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

@dataclass
class ToolCallRequest:
    id: str
    name: str
    arguments: dict[str, Any]

@dataclass
class LLMResponse:
    content: str | None
    tool_calls: list[ToolCallRequest] = None
    finish_reason: str = "stop"
    usage: dict[str, int] = None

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

    @abstractmethod
    def get_default_model(self) -> str:
        pass
```

**LiteLLM实现**（参考Nanobot）：

```python
# fuanagent/providers/litellm_provider.py
import os
from litellm import acompletion
import json
from .base import LLMProvider, LLMResponse, ToolCallRequest

class LiteLLMProvider(LLMProvider):
    def __init__(self, api_key: str | None, api_base: str | None, default_model: str):
        self.api_key = api_key
        self.api_base = api_base
        self.default_model = default_model

        # 检测提供商类型
        self.is_openrouter = (api_key and api_key.startswith("sk-or-"))

    async def chat(self, messages, tools, model, max_tokens, temperature) -> LLMResponse:
        # 实现调用逻辑
        pass
```

**测试用例**：

```python
# tests/test_provider.py
import pytest
from fuanagent.providers.litellm_provider import LiteLLMProvider

@pytest.mark.asyncio
async def test_simple_chat():
    provider = LiteLLMProvider(
        api_key="test",
        api_base=None,
        default_model="openai/gpt-4o"
    )

    response = await provider.chat(
        messages=[{"role": "user", "content": "Say 'Hello'"}],
        tools=None,
        model="openai/gpt-4o",
        max_tokens=100,
        temperature=0.0
    )

    assert "Hello" in response.content
```

### Week 2: Agent循环 + 基础工具

#### Day 6-7: 工具系统基础

**核心组件**：

```python
# fuanagent/agent/tools/base.py
from abc import ABC, abstractmethod
from typing import Any

class Tool(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        pass

    @property
    @abstractmethod
    def parameters(self) -> dict[str, Any]:
        pass

    @abstractmethod
    async def execute(self, **kwargs) -> str:
        pass

    def to_schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters
            }
        }
```

```python
# fuanagent/agent/tools/registry.py
from typing import Any

class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def get_definitions(self) -> list[dict]:
        return [tool.to_schema() for tool in self._tools.values()]

    async def execute(self, name: str, params: dict) -> str:
        tool = self._tools.get(name)
        if not tool:
            return f"Error: Tool '{name}' not found"
        return await tool.execute(**params)
```

**实现基础工具**：

```python
# fuanagent/agent/tools/filesystem.py
from pathlib import Path
from .base import Tool

class ReadFileTool(Tool):
    name = "read_file"
    description = "Read the contents of a file"
    parameters = {
        "type": "object",
        "properties": {
            "path": {"type": "string"}
        },
        "required": ["path"]
    }

    async def execute(self, path: str) -> str:
        file_path = Path(path).expanduser()
        if not file_path.exists():
            return f"Error: File not found: {path}"
        return file_path.read_text(encoding="utf-8")
```

#### Day 8-9: Agent Loop核心

**核心实现**（简化版）：

```python
# fuanagent/agent/loop.py
import asyncio
from fuanagent.bus.events import InboundMessage, OutboundMessage
from fuanagent.providers.base import LLMProvider

class AgentLoop:
    def __init__(
        self,
        provider: LLMProvider,
        workspace: Path,
        model: str,
        max_iterations: int = 20
    ):
        self.provider = provider
        self.workspace = workspace
        self.model = model
        self.max_iterations = max_iterations

        self.tools = ToolRegistry()
        self._register_default_tools()

    def _register_default_tools(self) -> None:
        from fuanagent.agent.tools.filesystem import ReadFileTool, WriteFileTool
        self.tools.register(ReadFileTool())
        self.tools.register(WriteFileTool())

    async def process_direct(self, content: str) -> str:
        """处理单条消息（简化版，无会话）"""
        messages = [
            {"role": "system", "content": self._build_system_prompt()},
            {"role": "user", "content": content},
        ]

        iteration = 0
        while iteration < self.max_iterations:
            response = await self.provider.chat(
                messages=messages,
                tools=self.tools.get_definitions(),
                model=self.model
            )

            if response.has_tool_calls:
                # 执行工具
                messages.append({
                    "role": "assistant",
                    "tool_calls": [tc.__dict__ for tc in response.tool_calls]
                })

                for tool_call in response.tool_calls:
                    result = await self.tools.execute(tool_call.name, tool_call.arguments)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result
                    })
            else:
                return response.content

            iteration += 1

        return "Max iterations reached"

    def _build_system_prompt(self) -> str:
        return """You are an AI assistant.

## Available Tools
- read_file(path): Read file contents
- write_file(path, content): Write content to file

Use tools when needed to accomplish user requests."""
```

**测试用例**：

```python
# tests/test_agent.py
import pytest
from fuanagent.agent.loop import AgentLoop
from fuanagent.providers.litellm_provider import LiteLLMProvider

@pytest.mark.asyncio
async def test_simple_chat():
    provider = LiteLLMProvider(api_key="test", api_base=None, default_model="openai/gpt-4o")
    agent = AgentLoop(provider, Path("/tmp"), model="openai/gpt-4o")

    response = await agent.process_direct("What is 2+2?")
    assert "4" in response

@pytest.mark.asyncio
async def test_tool_call():
    # 测试工具调用
    pass
```

#### Day 10: CLI命令

**实现基础CLI**：

```python
# fuanagent/cli/commands.py
import typer
from fuanagent.config.loader import load_config
from fuanagent.agent.loop import AgentLoop
from fuanagent.providers.litellm_provider import LiteLLMProvider
import asyncio

app = typer.Typer()

@app.command()
def onboard():
    """初始化配置"""
    typer.echo("🚀 Initializing FuanAgent...")
    # 创建配置目录和文件
    typer.echo("✅ Configuration created at ~/.fuanagent/config.json")
    typer.echo("\nNext steps:")
    typer.echo("1. Add API key to ~/.fuanagent/config.json")
    typer.echo("2. Run: fuanagent agent -m 'Hello!'")

@app.command()
def agent(message: str = None):
    """与Agent交互"""
    config = load_config()
    provider = LiteLLMProvider(
        api_key=config.get_api_key(),
        api_base=config.get_api_base(),
        default_model=config.agents.defaults.model
    )

    agent = AgentLoop(
        provider=provider,
        workspace=config.workspace_path,
        model=config.agents.defaults.model,
    )

    if message:
        response = asyncio.run(agent.process_direct(message))
        typer.echo(f"\n🤖 {response}")
    else:
        # 交互模式
        typer.echo("🤖 FuanAgent ready! Type 'exit' to quit.")
        while True:
            user_input = typer.prompt("You")
            if user_input.lower() == "exit":
                break
            response = asyncio.run(agent.process_direct(user_input))
            typer.echo(f"\n🤖 {response}\n")

if __name__ == "__main__":
    app()
```

**配置项目入口**（pyproject.toml）：

```toml
[project.scripts]
fuanagent = "fuanagent.cli.commands:app"
```

### Week 1-2 里程碑检查

- [x] 项目结构搭建完成
- [x] 配置系统可加载配置
- [x] LLM Provider可调用API
- [x] 基础工具（read/write）可用
- [x] Agent循环可处理简单对话和工具调用
- [x] CLI命令可用

**演示用例**：

```bash
$ fuanagent onboard
$ fuanagent agent -m "What is 2+2?"
🤖 2+2 equals 4.

$ fuanagent agent -m "Write 'Hello World' to test.txt"
🤖 Created test.txt with content: Hello World
```

---

## Phase 2 - 核心Agent功能

**周期**：3周
**目标**：完善Agent核心能力

### Week 3: 完整工具集 + 安全机制

#### Day 11-12: 文件工具完善

**新增工具**：

- `edit_file()` - 精确替换文件内容
- `list_dir()` - 列出目录内容

**实现**：

```python
class EditFileTool(Tool):
    name = "edit_file"
    description = "Edit a file by replacing old_text with new_text"
    parameters = {
        "type": "object",
        "properties": {
            "path": {"type": "string"},
            "old_text": {"type": "string"},
            "new_text": {"type": "string"}
        },
        "required": ["path", "old_text", "new_text"]
    }

    async def execute(self, path: str, old_text: str, new_text: str) -> str:
        file_path = Path(path).expanduser()
        content = file_path.read_text(encoding="utf-8")

        if old_text not in content:
            return f"Error: old_text not found in file"

        if content.count(old_text) > 1:
            return f"Warning: old_text appears {content.count(old_text)} times. Only first occurrence replaced"

        new_content = content.replace(old_text, new_text, 1)
        file_path.write_text(new_content, encoding="utf-8")

        return f"Replaced 1 occurrence in {path}"

class ListDirTool(Tool):
    name = "list_dir"
    description = "List directory contents"
    parameters = {
        "type": "object",
        "properties": {
            "path": {"type": "string"}
        },
        "required": ["path"]
    }

    async def execute(self, path: str) -> str:
        dir_path = Path(path).expanduser()
        items = []

        for item in dir_path.iterdir():
            icon = "📁" if item.is_dir() else "📄"
            items.append(f"{icon} {item.name}")

        return "\n".join(sorted(items))
```

#### Day 13-14: Shell执行工具 + 安全防护

**核心安全机制**：

```python
# fuanagent/agent/tools/shell.py
import asyncio
import re
import shlex
from pathlib import Path

class ExecTool(Tool):
    name = "exec"
    description = "Execute a shell command (with safety guards)"
    parameters = {
        "type": "object",
        "properties": {
            "command": {"type": "string"},
            "working_dir": {"type": "string"}
        },
        "required": ["command"]
    }

    def __init__(self, timeout: int = 60, restrict_to_workspace: bool = False):
        self.timeout = timeout
        self.restrict_to_workspace = restrict_to_workspace

        # 黑名单
        self.deny_patterns = [
            r"\brm\s+-[rf]{1,2}\b",
            r"\b(format|mkfs|diskpart)\b",
            r"\b(shutdown|reboot)\b",
            r":\(\)\s*\{.*\};\s*:",
        ]

    def _guard_command(self, command: str, cwd: Path) -> str | None:
        # 1. 黑名单检测
        for pattern in self.deny_patterns:
            if re.search(pattern, command.lower()):
                return f"Error: Command blocked (dangerous pattern)"

        # 2. 工作区限制
        if self.restrict_to_workspace:
            if ".." in command or "\\\\" in command:
                return "Error: Path traversal detected"

        return None

    async def execute(self, command: str, working_dir: str | None = None) -> str:
        cwd = Path(working_dir).expanduser() if working_dir else Path.cwd()

        # 安全检查
        guard_error = self._guard_command(command, cwd)
        if guard_error:
            return guard_error

        # 执行命令
        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self.timeout
            )

            result = stdout.decode("utf-8", errors="replace")
            if stderr:
                result += f"\nSTDERR:\n{stderr.decode()}"

            if process.returncode != 0:
                result += f"\nExit code: {process.returncode}"

            # 截断输出
            if len(result) > 10000:
                result = result[:10000] + "\n... (truncated)"

            return result

        except asyncio.TimeoutError:
            if process:
                process.kill()
            return f"Error: Timeout after {self.timeout}s"
```

#### Day 15: Web工具

**Web搜索和抓取**：

```python
# fuanagent/agent/tools/web.py
import httpx
import json

class WebSearchTool(Tool):
    name = "web_search"
    description = "Search the web using Brave Search API"
    parameters = {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "count": {"type": "integer", "default": 5}
        },
        "required": ["query"]
    }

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
    description = "Fetch URL and extract readable content"
    parameters = {
        "type": "object",
        "properties": {
            "url": {"type": "string"},
            "maxChars": {"type": "integer", "default": 50000}
        },
        "required": ["url"]
    }

    async def execute(self, url: str, maxChars: int = 50000) -> str:
        # URL验证
        if not url.startswith(("http://", "https://")):
            return f"Error: Invalid URL protocol: {url}"

        # 获取内容
        async with httpx.AsyncClient(follow_redirects=True, max_redirects=5) as client:
            r = await client.get(url, timeout=30.0)

        # 内容提取（简化版）
        ctype = r.headers.get("content-type", "")
        if "application/json" in ctype:
            text = json.dumps(r.json(), indent=2)
            extractor = "json"
        else:
            text = r.text
            extractor = "raw"

        # 截断
        if len(text) > maxChars:
            text = text[:maxChars] + "\n... (truncated)"

        return json.dumps({
            "url": url,
            "finalUrl": str(r.url),
            "status": r.status_code,
            "extractor": extractor,
            "text": text
        }, indent=2)
```

### Week 4: 会话管理 + 记忆系统

#### Day 16-17: 会话管理

**Session + SessionManager**：

```python
# fuanagent/session/manager.py
import json
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field

@dataclass
class Session:
    key: str
    messages: list[dict] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def add_message(self, role: str, content: str) -> None:
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        })
        self.updated_at = datetime.now()

    def get_history(self, max_messages: int = 50) -> list[dict]:
        recent = self.messages[-max_messages:]
        return [{"role": m["role"], "content": m["content"]} for m in recent]

class SessionManager:
    def __init__(self, workspace: Path):
        self.sessions_dir = workspace / ".sessions"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self._cache: dict[str, Session] = {}

    def _get_session_path(self, key: str) -> Path:
        safe_key = key.replace(":", "_").replace("/", "_")
        return self.sessions_dir / f"{safe_key}.jsonl"

    def get_or_create(self, key: str) -> Session:
        if key in self._cache:
            return self._cache[key]

        # 从磁盘加载
        session = self._load(key)
        if session is None:
            session = Session(key=key)

        self._cache[key] = session
        return session

    def save(self, session: Session) -> None:
        path = self._get_session_path(session.key)

        with open(path, "w") as f:
            # 元数据
            f.write(json.dumps({
                "_type": "metadata",
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat(),
            }) + "\n")

            # 消息
            for msg in session.messages:
                f.write(json.dumps(msg) + "\n")
```

#### Day 18-19: 记忆系统

**MemoryStore**：

```python
# fuanagent/agent/memory.py
from pathlib import Path
from datetime import datetime

class MemoryStore:
    def __init__(self, workspace: Path):
        self.memory_dir = workspace / "memory"
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.memory_file = self.memory_dir / "MEMORY.md"

    def get_today_file(self) -> Path:
        today = datetime.now().strftime("%Y-%m-%d")
        return self.memory_dir / f"{today}.md"

    def read_today(self) -> str:
        path = self.get_today_file()
        return path.read_text() if path.exists() else ""

    def append_today(self, content: str) -> None:
        path = self.get_today_file()
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"\n{content}")

    def read_long_term(self) -> str:
        return self.memory_file.read_text() if self.memory_file.exists() else ""

    def write_long_term(self, content: str) -> None:
        self.memory_file.write_text(content, encoding="utf-8")

    def get_memory_context(self) -> str:
        parts = []

        long_term = self.read_long_term()
        if long_term:
            parts.append("## Long-term Memory\n" + long_term)

        today = self.read_today()
        if today:
            parts.append("## Today's Notes\n" + today)

        return "\n\n".join(parts)
```

#### Day 20: 上下文构建器

**ContextBuilder集成**：

```python
# fuanagent/agent/context.py
from pathlib import Path
from datetime import datetime
from .memory import MemoryStore
from .skills import SkillsLoader

class ContextBuilder:
    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.memory = MemoryStore(workspace)
        self.skills = SkillsLoader(workspace, builtin_path=...)

    def build_system_prompt(self) -> str:
        parts = []

        # 1. 核心身份
        parts.append(self._get_identity())

        # 2. 记忆
        memory = self.memory.get_memory_context()
        if memory:
            parts.append(f"# Memory\n\n{memory}")

        # 3. Skills
        skills_summary = self.skills.build_skills_summary()
        if skills_summary:
            parts.append(f"# Skills\n\n{skills_summary}")

        return "\n\n---\n\n".join(parts)

    def _get_identity(self) -> str:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"""# FuanAgent

You are an AI assistant.
Current time: {now}
Workspace: {self.workspace}

## Available Tools
- read_file, write_file, edit_file, list_dir
- exec
- web_search, web_fetch
"""

    def build_messages(self, history, current_message) -> list[dict]:
        messages = [
            {"role": "system", "content": self.build_system_prompt()},
        ]
        messages.extend(history)
        messages.append({"role": "user", "content": current_message})

        return messages
```

### Week 5: Skills系统

#### Day 21-22: Skills Loader

**Skills系统核心**：

```python
# fuanagent/agent/skills.py
import yaml
from pathlib import Path
import shutil

class SkillsLoader:
    def __init__(self, workspace: Path, builtin_path: Path):
        self.workspace = workspace
        self.builtin_path = builtin_path

    def list_skills(self) -> list[dict]:
        skills = []

        # 扫描用户Skills
        user_skills_dir = self.workspace / "skills"
        if user_skills_dir.exists():
            skills.extend(self._scan_dir(user_skills_dir))

        # 扫描内置Skills
        if self.builtin_path.exists():
            skills.extend(self._scan_dir(self.builtin_path))

        return skills

    def _scan_dir(self, dir_path: Path) -> list[dict]:
        skills = []

        for skill_dir in dir_path.iterdir():
            if not skill_dir.is_dir():
                continue

            skill_file = skill_dir / "SKILL.md"
            if not skill_file.exists():
                continue

            meta = self._parse_frontmatter(skill_file)
            available = self._check_requirements(meta.get("requires", {}))

            skills.append({
                "name": meta.get("name"),
                "description": meta.get("description"),
                "location": str(skill_file),
                "available": available,
            })

        return skills

    def _parse_frontmatter(self, file_path: Path) -> dict:
        content = file_path.read_text()

        if content.startswith("---"):
            _, meta_block, _ = content.split("---", 2)
            return yaml.safe_load(meta_block)

        return {}

    def _check_requirements(self, requires: dict) -> bool:
        # 检查二进制依赖
        for binary in requires.get("bins", []):
            if not shutil.which(binary):
                return False

        return True

    def load_skill(self, name: str) -> str | None:
        skills = self.list_skills()

        for skill in skills:
            if skill["name"] == name:
                return Path(skill["location"]).read_text()

        return None

    def build_skills_summary(self) -> str:
        skills = self.list_skills()

        lines = ["<skills>"]
        for skill in skills:
            lines.append(f'  <skill available="{str(skill["available"]).lower()}">')
            lines.append(f"    <name>{skill['name']}</name>")
            lines.append(f"    <description>{skill['description']}</description>")
            lines.append(f"    <location>{skill['location']}</location>")
            lines.append("  </skill>")
        lines.append("</skills>")

        return "\n".join(lines)
```

#### Day 23-25: 创建内置Skills

**内置Skills模板**：

```
fuanagent/skills/
├── README.md
├── weather/
│   └── SKILL.md
├── summary/
│   └── SKILL.md
└── developer/
    └── SKILL.md
```

**示例Skill**：

```markdown
# fuanagent/skills/weather/SKILL.md
---
name: weather
description: Get current weather using wttr.in API
metadata: {
  "nanobot": {
    "emoji": "🌤️",
    "requires": {"bins": ["curl"]}
  }
}
---

# Weather Skill

## Quick Format

```bash
curl -s "wttr.in/London?format=3"
# Output: London: ⛅️ +8°C
```

## Detailed Format

```bash
curl wttr.in/London
```

## Parameters

- `?format=3`: Compact format
- `?format=%t`: Temperature only
- `?format=%c`: Conditions only
```

### Week 3-5 里程碑检查

- [x] 完整工具集（文件/Shell/Web）
- [x] 安全防护机制（+ timeout/黑名单）
- [x] 会话管理（JSONL持久化）
- [x] 记忆系统（长期 + 每日）
- [x] Skills系统（加载/注册）
- [x] 内置Skills（3个示例）

**演示用例**：

```bash
$ fuanagent agent -m "Create a file with today's date"
🤖 Created daily_note.md with 2026-02-04 content

$ fuanagent agent -m "Remember: I prefer using Vim"
🤖 Saved to long-term memory

$ fuanagent agent -m "What's the weather in Tokyo?"
🤖 Tokyo: ☀️ +12°C
```

---

## Phase 3 - 渠道集成

**周期**：2周
**目标**：实现多渠道交互

### Week 6: 消息总线 + Telegram渠道 + Discord渠道（新增）

#### Day 29-30: Telegram渠道

**MessageBus实现**：

```python
# fuanagent/bus/events.py
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

@dataclass
class InboundMessage:
    channel: str
    sender_id: str
    chat_id: str
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    media: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def session_key(self) -> str:
        return f"{self.channel}:{self.chat_id}"

@dataclass
class OutboundMessage:
    channel: str
    chat_id: str
    content: str
    reply_to: str | None = None
    media: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
```

```python
# fuanagent/bus/queue.py
import asyncio
from typing import Callable, Awaitable

class MessageBus:
    def __init__(self):
        self.inbound: asyncio.Queue[InboundMessage] = asyncio.Queue()
        self.outbound: asyncio.Queue[OutboundMessage] = asyncio.Queue()

    async def publish_inbound(self, msg: InboundMessage) -> None:
        await self.inbound.put(msg)

    async def consume_inbound(self) -> InboundMessage:
        return await self.inbound.get()

    async def publish_outbound(self, msg: OutboundMessage) -> None:
        await self.outbound.put(msg)

    async def consume_outbound(self) -> OutboundMessage:
        return await self.outbound.get()
```

#### Day 28-30: Telegram渠道

**TelegramChannel实现**：

```python
# fuanagent/channels/telegram.py
from fuanagent.channels.base import BaseChannel
from fuanagent.bus.events import InboundMessage, OutboundMessage
from python-telegram_bot import (
    Application,
    MessageHandler,
    filters
)

class TelegramChannel(BaseChannel):
    name = "telegram"

    def __init__(self, config: TelegramConfig, bus: MessageBus):
        super().__init__(config, bus)
        self._app: Application | None = None

    async def start(self) -> None:
        self._running = True

        self._app = Application.builder().token(self.config.token).build()

        self._app.add_handler(MessageHandler(
            (filters.TEXT | filters.PHOTO) & ~filters.COMMAND,
            self._on_message
        ))

        await self._app.initialize()
        await self._app.start()
        await self._app.updater.start_polling(
            allowed_updates=["message"],
            drop_pending_updates=True
        )

        while self._running:
            await asyncio.sleep(1)

    async def _on_message(self, update, context):
        message = update.message
        user = update.effective_user

        sender_id = f"{user.id}|{user.username}" if user.username else str(user.id)

        await self._handle_message(
            sender_id=sender_id,
            chat_id=str(message.chat_id),
            content=message.text or "[empty]",
            metadata={"message_id": message.message_id}
        )

    async def send(self, msg: OutboundMessage) -> None:
        html_content = _markdown_to_html(msg.content)

        await self._app.bot.send_message(
            chat_id=int(msg.chat_id),
            text=html_content,
            parse_mode="HTML"
        )

def _markdown_to_html(text: str) -> str:
    import re

    # 保护代码块
    text = re.sub(r'```(\w*)\n?([\s\S]*?)```',
                 lambda m: f'<pre><code>{m[2]}</code></pre>', text)

    # 转义HTML
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    # 转换粗体
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)

    # 转换斜体
    text = re.sub(r'(?<!\w)_([^_]+)_(?!\w)', r'<i>\1</i>', text)

    return text
```

### Week 7: 渠道管理器 + Gateway

#### Day 31-32: 渠道管理器

**ChannelManager**：

```python
# fuanagent/channels/manager.py
class ChannelManager:
    def __init__(self, config: Config, bus: MessageBus):
        self.config = config
        self.bus = bus
        self.channels: dict[str, BaseChannel] = {}
        self._dispatch_task: asyncio.Task | None = None

        self._init_channels()

    def _init_channels(self):
        """初始化渠道基於配置"""
        
        # Discord渠道（優先級最高）
        if self.config.channels.discord.enabled:
            try:
                from fuanagent.channels.discord import DiscordChannel
                self.channels["discord"] = DiscordChannel(
                    self.config.channels.discord,
                    self.bus
                )
                logger.info("Discord channel enabled ✅")
            except ImportError as e:
                logger.warning(f"Discord channel not available: {e}")
        
        # Telegram渠道
        if self.config.channels.telegram.enabled:
        if self.config.channels.telegram.enabled:
            from fuanagent.channels.telegram import TelegramChannel
            self.channels["telegram"] = TelegramChannel(
                self.config.channels.telegram,
                self.bus
            )

    async def start_all(self):
        # 启动出站分发器
        self._dispatch_task = asyncio.create_task(self._dispatch_outbound())

        # 启动所有渠道
        tasks = [
            asyncio.create_task(channel.start())
            for channel in self.channels.values()
        ]

        await asyncio.gather(*tasks, return_exceptions=True)

    async def _dispatch_outbound(self):
        while True:
            try:
                msg = await asyncio.wait_for(
                    self.bus.consume_outbound(),
                    timeout=1.0
                )

                channel = self.channels.get(msg.channel)
                if channel:
                    await channel.send(msg)

            except asyncio.TimeoutError:
                continue
```

#### Day 33-35: Gateway命令

**Gateway实现**：

```python
# fuanagent/cli/commands.py
@app.command()
def gateway():
    """启动Gateway服务"""
    config = load_config()

    # 创建组件
    bus = MessageBus()
    provider = LiteLLMProvider(...)
    agent = AgentLoop(..., bus=bus)
    channels = ChannelManager(config, bus)

    # 运行循环
    async def run():
        await asyncio.gather(
            agent.run(),
            channels.start_all(),
        )

    asyncio.run(run())

# 更新AgentLoop.run()
class AgentLoop:
    async def run(self):
        while self._running:
            try:
                msg = await asyncio.wait_for(
                    self.bus.consume_inbound(),
                    timeout=1.0
                )

                response = await self._process_message(msg)

                if response:
                    await self.bus.publish_outbound(response)

            except asyncio.TimeoutError:
                continue
```

### Week 6-7 里程碑检查

- [x] MessageBus实现
- [x] Telegram渠道可用
- [x] Gateway命令可启动多渠道服务
- [x] 端到端通信（Telegram ↔ Agent）

**演示用例**：

```bash
# Terminal 1: Gateway
$ fuanagent gateway
🚀 Starting FuanAgent Gateway...
📡 Telegram channel started
📡 Inbound bus listening...

# Telegram
User@123456: Hello!

# Terminal output
📨 Received: Hello 📤 Sent: Hi there! How can I help?
```

---

## Phase 4 - 高级特性

**周期**：2周
**目标**：完整功能对等

### Week 8: 子Agent系统

#### Day 36-38: SubagentManager

**子Agent实现**（参考Nanobot）：

```python
# fuanagent/agent/subagent.py
import asyncio
import uuid
from fuanagent.tools.base import Tool
from fuanagent.tools.registry import ToolRegistry

class SubagentManager:
    def __init__(
        self,
        provider: LLMProvider,
        workspace: Path,
        bus: MessageBus,
        model: str,
    ):
        self.provider = provider
        self.workspace = workspace
        self.bus = bus
        self.model = model

        self._running_tasks: dict[str, asyncio.Task] = {}

    async def spawn(
        self,
        task: str,
        label: str | None,
        origin_channel: str,
        origin_chat_id: str,
    ) -> str:
        task_id = str(uuid.uuid4())[:8]

        bg_task = asyncio.create_task(
            self._run_subagent(task_id, task, label, origin_channel, origin_chat_id)
        )

        self._running_tasks[task_id] = bg_task

        return f"Subagent [{label}] started (id: {task_id})"

    async def _run_subagent(self, task_id, task, label, origin_channel, origin_chat_id):
        try:
            # 受限工具集（无message、spawn）
            tools = ToolRegistry()
            tools.register(ReadFileTool())
            tools.register(WriteFileTool())
            tools.register(ExecTool(...))

            # 专用系统提示词
            system_prompt = f"""# Subagent

You are a subagent spawned to complete a specific task.

## Your Task
{task}

## Rules
1. Stay focused
2. Report results back
3. Be concise
"""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": task},
            ]

            # Agent循环（最多15次）
            iteration = 0
            final_result = None

            while iteration < 15:
                iteration += 1

                response = await self.provider.chat(
                    messages=messages,
                    tools=tools.get_definitions(),
                    model=self.model
                )

                # ... 工具调用逻辑 ...

                if not response.has_tool_calls:
                    final_result = response.content
                    break

            # 宣布结果
            await self._announce_result(
                task_id,
                label or task_id,
                task,
                final_result,
                origin_channel,
                origin_chat_id
            )

        except Exception as e:
            await self._announce_result(..., f"Error: {str(e)}", ...)

    async def _announce_result(self, task_id, label, task, result, origin_channel, origin_chat_id):
        content = f"""[Subagent '{label}' completed]

Task: {task}

Result:
{result}
"""

        msg = InboundMessage(
            channel="system",
            sender_id="subagent",
            chat_id=f"{origin_channel}:{origin_chat_id}",
            content=content
        )

        await self.bus.publish_inbound(msg)
```

**新增Spawn工具**：

```python
# fuanagent/agent/tools/spawn.py
from .base import Tool

class SpawnTool(Tool):
    name = "spawn"
    description = "Spawn a subagent for background tasks"
    parameters = {
        "type": "object",
        "properties": {
            "task": {"type": "string"},
            "label": {"type": "string"}
        },
        "required": ["task"]
    }

    def __init__(self, manager: SubagentManager):
        self._manager = manager
        self._origin_channel = "cli"
        self._origin_chat_id = "direct"

    def set_context(self, channel: str, chat_id: str):
        self._origin_channel = channel
        self._origin_chat_id = chat_id

    async def execute(self, task: str, label: str | None) -> str:
        return await self._manager.spawn(
            task=task,
            label=label,
            origin_channel=self._origin_channel,
            origin_chat_id=self._origin_chat_id
        )
```

#### Day 39-40: 子Agent测试

**测试用例**：

```bash
$ fuanagent agent -m "Research AI trends and summarize"
🤖 Subagent [Research] started (id: a1b2c3d4)
🤖 [Subagent Research completed]
    Result:
    Here's a summary of the top AI trends...
```

### Week 9: WhatsApp + Cron/Heartbeat

#### Day 41-43: WhatsApp渠道（可选）

**简化方案**（使用已有桥接工具）：

1. 使用 `whatsapp-web.js` 或 `baileys` Node.js桥接
2. 实现Python WebSocket客户端
3. 集成到ChannelManager

**架构**：

```
WhatsApp → Baileys (Node.js) → WebSocket → Python → MessageBus → Agent
```

#### Day 44-45: Cron定时任务

**CronService**：

```python
# fuanagent/cron/service.py
import asyncio
from croniter import croniter
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

@dataclass
class CronSchedule:
    kind: str  # "cron", "every"
    expr: str | None = None
    every_ms: int | None = None

@dataclass
class CronJob:
    id: str
    name: str
    schedule: CronSchedule
    message: str
    enabled: bool = True

class CronService:
    def __init__(self, on_job: Callable):
        self.on_job = on_job
        self.jobs: list[CronJob] = []
        self._timer_task: asyncio.Task | None = None
        self._running = False

    def add_job(self, name: str, schedule: CronSchedule, message: str) -> CronJob:
        job = CronJob(
            id=str(uuid.uuid4())[:8],
            name=name,
            schedule=schedule,
            message=message
        )
        self.jobs.append(job)
        return job

    async def start(self):
        self._running = True
        self._recompute_next_runs()
        self._arm_timer()

    def _arm_timer(self):
        if self._timer_task:
            self._timer_task.cancel()

        next_wake = self._get_next_wake_ms()
        if not next_wake:
            return

        delay_s = max(0, next_wake - _now_ms()) / 1000

        async def tick():
            await asyncio.sleep(delay_s)
            await self._on_timer()

        self._timer_task = asyncio.create_task(tick())

    async def _on_timer(self):
        now = _now_ms()
        due_jobs = [
            j for j in self.jobs
            if j.enabled and j.state.next_run_at_ms and now >= j.state.next_run_at_ms
        ]

        for job in due_jobs:
            await self.on_job(job)
            # 计算下次运行
            job.state.next_run_at_ms = _compute_next_run(job.schedule, now)

        self._arm_timer()
```

#### Day 46-47: Heartbeat服务

**HeartbeatService**：

```python
# fuanagent/heartbeat/service.py
import asyncio
from pathlib import Path

class HeartbeatService:
    def __init__(
        self,
        workspace: Path,
        on_heartbeat: Callable,
        interval_s: int = 1800
    ):
        self.workspace = workspace
        self.on_heartbeat = on_heartbeat
        self.interval_s = interval_s
        self._running = False
        self._timer_task: asyncio.Task | None = None

    async def start(self):
        self._running = True
        self._timer_task = asyncio.create_task(self._loop())

    async def _loop(self):
        while self._running:
            await asyncio.sleep(self.interval_s)
            await self._on_heartbeat()

    async def _on_heartbeat(self):
        heartbeat_file = self.workspace / "HEARTBEAT.md"

        if not heartbeat_file.exists() or not heartbeat_file.read_text():
            return

        # 让Agent处理
        await self.on_heartbeat("Check HEARTBEAT.md for tasks")
```

### Week 8-9 里程碑检查

- [x] 子Agent系统可用
- [x] Spawn工具注册
- [x] Cron定时任务
- [x] Heartbeat心跳检查
- [ ] WhatsApp渠道（可选）

---

## 技术规范

### Python版本

- **最低版本**: Python 3.11
- **推荐版本**: Python 3.12
- **原因**: 异步特性、类型注解、性能优化

### 依赖版本锁定

```toml
[project]
dependencies = [
    "typer>=0.9.0",
    "litellm>=1.0.0",
    "pydantic>=2.0.0",
    "pydantic-settings>=2.0.0",
    "loguru>=0.7.0",
    "rich>=13.0.0",
    "httpx>=0.25.0",
    "croniter>=2.0.0",
    "python-telegram-bot>=21.0",
    "pyyaml>=6.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-asyncio>=0.21.0",
    "ruff>=0.1.0",
    "mypy>=1.0.0",
]
```

### 代码规范

使用 `ruff` 进行代码检查：

```bash
# 安装
pip install ruff

# 检查
ruff check fuanagent/

# 自动修复
ruff check --fix fuanagent/

# 格式化
black fuanagent/
```

### 类型检查

使用 `mypy` 进行静态类型检查：

```bash
# 安装
pip install mypy

# 运行
mypy fuanagent/
```

---

## 测试策略

### 测试金字塔

```
        /\
       /E2E\           集成测试
      /------\         (Gateway完整流程)
     /  集成  \        单元测试
    /----------\       (工具、Provider)
   /    单元     \     (最小测试粒度)
  /______________\
```

### 单元测试覆盖

| 模块 | 测试文件 | 覆盖率目标 |
|-----|---------|-----------|
| 配置系统 | `test_config.py` | 90% |
| LLM Provider | `test_provider.py` | 85% |
| 工具系统 | `test_tools.py` | 90% |
| 会话管理 | `test_session.py` | 90% |
| 记忆系统 | `test_memory.py` | 85% |
| Skills | `test_skills.py` | 80% |
| 消息总线 | `test_bus.py` | 90% |

### 集成测试

| 场景 | 测试用例 |
|-----|---------|
| Agent循环 | 测试完整的对话流程 + 工具调用 |
| 渠道集成 | 测试Telegram端到端通信 |
| 子Agent | 测试spawn和结果通知 |
| Cron | 测试定时任务调度 |

### E2E测试

使用 `pytest-asyncio` 模拟真实场景：

```python
# tests/e2e/test_telegram.py
import pytest
from fuanagent.cli.commands import gateway

@pytest.mark.asyncio
async def test_telegram_to_agent_and_back():
    # 启动Gateway
    # 发送Telegram消息
    # 验证Agent响应
    # 清理
    pass
```

---

## 风险与应对

### 技术风险

| 风险 | 概率 | 影响 | 应对策略 |
|-----|------|------|---------|
| **LLM API变更** | 中 | 高 | 使用LiteLLM统一接口，快速适配 |
| **WhatsApp Bridge不稳定** | 中 | 中 | 优先实现Telegram，WhatsApp作为可选 |
| **异步编程复杂性** | 低 | 中 | 充分使用pytest-asyncio测试 |
| **依赖冲突** | 低 | 低 | 使用uv或virtualenv隔离环境 |

### 时间风险

| 阶段 | 风险 | 应对 |
|-----|------|------|
| **Phase 1** | 基础框架耗时过长 | 先实现MVP（Agent + 2个工具） |
| **Phase 2** | 工具安全复杂度高 | 简化黑名单，后续增强 |
| **Phase 3** | 渠道集成超时 | 仅实现Telegram，WhatsApp延后 |
| **Phase 4** | 子Agent调试困难 | 预留2天缓冲时间 |

### 质量风险

| 风险 | 应对 |
|-----|------|
| **测试覆盖不足** | 每个模块必须至少有1个测试用例 |
| **代码不规范** | 配置pre-commit hook（ruff） |
| **文档缺失** | 代码实现后立即更新文档 |

---

## 进度跟踪

### 甘特图

```
Phase        Week 1  Week 2  Week 3  Week 4  Week 5  Week 6  Week 7  Week 8  Week 9
基础框架      █████  █████
核心功能                      █████  █████  █████
渠道集成                                        █████  █████
高级特性                                                              █████  █████
```

### 每周检查清单

**Week 1-2**:
- [ ] 配置系统可用
- [ ] LLM Provider可调用
- [ ] 基础工具（read/write）测试通过
- [ ] CLI命令可运行

**Week 3-5**:
- [ ] 所有工具实现并测试
- [ ] 会话持久化正常
- [ ] 记忆系统记录/读取正常
- [ ] Skills加载正常

**Week 6-7**:
- [ ] MessageBus通信正常
- [ ] Telegram收发消息
- [ ] Gateway可稳定运行

**Week 8-9**:
- [ ] 子Agentspawn和通知正常
- [ ] Cron定时任务执行
- [ ] Heartbeat检查机制

---

## 部署与发布

### 开发环境

```bash
# 克隆
git clone https://github.com/your-org/fuanagent.git
cd fuanagent

# 安装
pip install -e ".[dev]"

# 初始化
fuanagent onboard

# 测试
pytest tests/

# 运行
fuanagent agent -m "Hello"
```

### 生产部署

**方式1: pip安装**

```bash
pip install fuanagent-ai
fuanagent gateway
```

**方式2: Docker**

```bash
docker build -t fuanagent .
docker run -v ~/.fuanagent:/root/.fuanagent -p 18790:18790 fuanagent gateway
```

**方式3: Systemd服务**

```ini
[Unit]
Description=FuanAgent Gateway
After=network.target

[Service]
Type=simple
User=fuanagent
WorkingDirectory=/home/fuanagent
ExecStart=/usr/bin/fuanagent gateway
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## 总结

### 关键成功因素

1. **分阶段实施**：避免一次性构建所有功能
2. **测试驱动**：每个模块先写测试
3. **文档同步**：代码和文档保持更新
4. **持续集成**：CI/CD自动运行测试
5. **用户反馈**：早期发布MVP收集反馈

### 下一步行动

1. **立即开始**：设置项目结构和依赖
2. **Week 1目标**：完成配置系统 + LLM Provider
3. **持续迭代**：按计划每周推进一个阶段
4. **灵活调整**：根据实际情况调整优先级

---

**路线图版本**: v1.0
**创建日期**: 2026-02-04
**预计完成**: 2026-04-08（9周后）
