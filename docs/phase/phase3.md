# Phase 3（V3）：安全与稳定性硬化

最后更新：2026-03-06
状态：进行中

## 1. 阶段目标

对应阶段目标：
1. 安全策略强化并可追溯。
2. 关键链路可长期稳定运行。
3. Subagent 具备“可观测 + 可回收结果 + 防重复创建”能力。
4. 修复 skills 加载与运行时继承问题。
5. 改善长会话持续性与存储一致性。
6. 补齐 Playwright 自动化长跑链路的工程化支撑。

## 2. 已有基础

当前代码中，以下能力已可视为 Phase 3 的基础完成项：
- Control Plane 已支持 token 校验。
- Discord 已有基础 allowlist（`allowGuilds`、`allowChannels`、`allowFrom`）。
- `exec` 已有危险命令审批、deny pattern、输出证据和结构化审计。
- Subagent 已支持后台运行、状态查询、取消和同标签 running 任务复用。
- Heartbeat 已提供基础运行时可观察性。

## 3. 仍需完成的核心任务

### 3.1 最小安全验证机制
- 收敛 Gateway 与渠道访问控制点。
- 保留单用户优先，不引入复杂权限层级。
- 逐步为后续策略引擎预留接口。

### 3.2 `exec` 风险控制强化
- 扩展 deny pattern。
- 补齐超时与输出截断统一配置。
- 增加高风险命令告警语义。

### 3.3 稳定性工程
- 长时运行测试（至少 24h）。
- 渠道断线重连与任务超时处理。
- 故障注入与恢复测试。

### 3.4 Subagent 智能编排与结果管理
- follow-up 先查状态，再决定后续动作。
- 同会话同标签任务默认复用 running 任务。
- 子任务完成后自动回推结果到当前会话。
- 统一 running/done/failed/cancelled/unavailable 语义。
- 运行中按固定间隔播报。
- 超时、失败、取消要有结构化回报。
- 群聊自动回推时降低频道噪声。

### 3.5 运行时骨架补齐
- 统一 runtime 装配，避免 CLI 与 Gateway 参数漂移。
- Subagent 创建时继承主 Agent 的关键 runtime 配置。
- 提取最小路由抽象，为后续多渠道或多 agent 留接口。

## 4. 测试任务

- 安全策略测试。
- 审计日志完整性测试。
- 异常恢复测试。
- 长时冒烟测试。
- Subagent 编排测试：
  - 同会话同标签重复请求时复用现有 running 任务。
  - follow-up 不会触发重复 spawn。
  - running/done/failed/cancelled/unavailable 状态准确。
  - done 后自动回推摘要，并包含 `task_id/session_key/label/status`。
  - running 期间按固定周期播报，超时后结构化回报。
  - 失败与取消回报包含错误摘要和建议动作。

## 5. 当前判断

Phase 3 不是“从零开始”，但也远未完成。
当前最需要补的不是更多功能，而是把现有运行时骨架压实：
- runtime factory
- route resolve
- subagent lifecycle
- storage policy

建议以 `docs/roadmap/FUANBOT_OPENCLAW_2_WEEK_REFACTOR_PLAN_20260306.md` 作为当前执行清单。
