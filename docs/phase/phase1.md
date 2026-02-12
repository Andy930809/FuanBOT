# Phase 1 - 基础框架执行记录

本阶段记录每个已上线功能的作用、实现路线与遇到的问题。

## 1) 项目结构与构建基础

1. 作用
- 建立 `src/` 佈局與可維護的目錄結構，確保模組清晰且便於擴展。

2. 实现路线
- 使用 `uv init` 初始化项目。
- 建立 `src/fuanagent/`、`tests/`、`docs/` 目录结构。
- 更新 `pyproject.toml`（Python 版本、腳本入口、pytest 設定、build-system）。
- 固定 `.python-version` 到 3.13.7 以匹配本机环境并满足 `>=3.11` 要求。

3. 遇到的问题
- `uv` 默认创建的 Python 3.10 虚拟环境不满足 `>=3.11` 约束，测试无法运行；已通过 `uv python pin 3.13.7` 解决。

## 2) 配置系统（Pydantic Settings）

1. 作用
- 提供结构化配置模型，支持 JSON 配置与环境变量覆盖，确保运行时配置可验证。

2. 实现路线
- 实作 `AppConfig`、`AgentsConfig`、`ProvidersConfig` 等模型。
- 新增 `load_config`，支持默认路径与手动路径读取。

3. 遇到的问题
- 初版合并配置时未触发模型解析，导致 `agents` 变成 `dict`；通过重新 `model_validate` 解决。

## 3) Provider 抽象与 LiteLLM 实现

1. 作用
- 抽象统一的 LLM 调用接口，便于后续替换或扩展更多模型供应商。

2. 实现路线
- 实作 `LLMProvider` 接口与 `LLMResponse` 结构。
- 实作 `LiteLLMProvider`，支持工具调用格式解析与 OpenAI 兼容参数。

3. 遇到的问题
- `glm-4.5` 在 OpenAI 兼容网关上调用时，LiteLLM 需要 `openai/` 前缀；已在 Provider 中自动补齐。

## 4) 基础工具集与工具注册表

1. 作用
- 提供最小可用文件读写能力，为 AgentLoop 的工具调用打底。

2. 实现路线
- 实作 `ReadFileTool`、`WriteFileTool` 与 `ToolRegistry`。
- 工具仅允许访问 workspace 内部路径，避免越界读写。

3. 遇到的问题
- 无阻断问题。

## 5) AgentLoop 最小实现

1. 作用
- 建立最小对话循环，支持工具调用迭代与基本回复。

2. 实现路线
- 实作 `AgentLoop.process_direct()`，支持 LLM → tools → LLM 流程。
- 设定最大迭代次数并返回错误提示。

3. 遇到的问题
- 无阻断问题。

## 6) CLI（onboard/agent）

1. 作用
- 提供最小可用命令行入口，便于本地交互与配置生成。

2. 实现路线
- `fuanagent onboard` 生成 JSON 配置骨架。
- `fuanagent agent` 支持单次与交互模式调用。

3. 遇到的问题
- 无阻断问题。

## 7) 测试与上线校验

1. 作用
- 确保配置、工具、Provider 与 AgentLoop 的最小行为可靠。

2. 实现路线
- 新增 `tests/test_config.py`、`tests/test_provider.py`、`tests/test_tools.py`、`tests/test_agent_loop.py`。
- 所有测试通过后视为本阶段功能上线。

3. 遇到的问题
- 初次运行测试因 Python 版本不满足要求而失败，已修复（见第 1 条）。
