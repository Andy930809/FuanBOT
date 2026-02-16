# Codex CLI 协作指南（Phase2）

最后更新：2026-02-16

## 1. 目的

本指南定义 bot 调用 Codex CLI 的最小可靠流程，目标是：

1. 过程透明：用户可看到“选了什么工具、在等什么、结果是什么”。
2. 证据完整：每次调用可复盘完整 stdout/stderr。
3. 风险可控：危险命令必须审批后执行。

## 2. 标准流程

1. 预检查
- 检查可执行文件：`where codex` 或 `codex --version`。
- 检查目录状态：`git status`。
- 不在可信目录时，优先 `git init`（或按策略显式跳过检查）。

2. 执行阶段
- 使用 `exec` 调用 `codex e '<task>'`。
- 运行期间持续播报等待状态（长任务不得静默）。

3. 证据回传
- 必须返回：
  - command
  - exit_code
  - output_file
- `output_file` 保存完整 stdout/stderr，聊天消息只放摘要。

4. 失败分流
- 环境缺失：提示缺失项并给出修复命令。
- 权限/沙箱失败：明确请求审批并复用同一命令。
- 超时：保留已输出日志，提示超时并给下一步建议。

## 3. 危险命令与审批

以下命令必须审批（示例）：`rm -rf`、`git reset --hard`、`Remove-Item`、`del`、`erase`。  
审批口令格式：`批准执行 <command>`。

## 4. 输出留存规范

1. 每次命令都落盘完整输出日志。
2. 日志文件名包含时间戳、会话标识、短哈希。
3. 日志至少包含：
- timestamp
- session_key
- command
- working_dir
- status
- exit_code
- duration_ms
- full output

## 5. 与 skill 的关系

本指南是 `codex-terminal-collab` skill 的来源文档。  
当本指南更新时，skill 需在同迭代同步更新。
