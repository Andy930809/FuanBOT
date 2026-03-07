# FuanBOT 路线图（按 Owner 已确认需求）

最后更新：2026-03-07

决策来源：`docs/overview/DECISIONS_20260213.md`
当前执行判断：`Phase 1` 已完成，`Phase 2` 已完成，`Phase 3` 已完成（骨架收口），`Phase 4` 暂不进入。

## 1. 产品目标（3个月）

目标仍围绕这三件事：
1. Discord 随叫随到，稳定调用本机编程助手（codex/opencode/claude code）。
2. 具备上网检索与网页获取能力，用于信息探索。
3. 记忆系统可演化，支持“把 xxx 加入记忆”写入长期记忆。

## 2. 当前阶段判断

### V1（Phase 1）
- 状态：已完成。
- 结果：Discord 基础链路、Web 工具、记忆写入、`exec` 审计、`message` 当前渠道回发已落地。

### V2（Phase 2）
- 状态：已完成（含存储策略收口）。
- 已完成：
  - WS 控制平面 v1
  - 最小 Web 控制台
  - `doctor`
  - Discord 多会话管理
  - Codex 输出证据与等待播报
  - SQLite 默认主路径冻结
  - SQLite 存储查询与导出
- 后续跟进：
  - 升级说明模板
  - 浏览器自动化闭环验收

### V3（Phase 3）
- 状态：已完成（骨架收口）。
- 已完成：
  - runtime 装配统一
  - 共享访问策略收敛
  - 最小路由抽象
  - Subagent 生命周期基础闭环
  - 存储策略冻结
  - `main.py` 与真实 CLI 入口对齐
  - `onboard` 默认配置改为复用共享 schema
  - Control Plane 非 loopback 暴露时强制要求 token
  - Web 控制台限制为 loopback 绑定
  - `web_fetch` 限制为公共 `http/https` URL
- 后续跟进：
  - 长时稳定性测试与故障注入
  - Subagent 重启恢复与群聊降噪
  - 浏览器自动化闭环验收

### V4（Phase 4）
- 状态：未进入。
- 原则：只有在 V1-V3 稳定后才讨论扩展能力。

## 3. 版本分期

## V1（Phase 1）

主题：先把“每天可用链路”打通并稳定。

核心交付：
- Discord 稳定对话。
- `@bot` 触发模式（静默默认）。
- `message` 工具最小实现（仅当前渠道回发）。
- Web 工具 v1（search + fetch）。
- 记忆写入指令（中文触发短语）落地。
- `exec` 审计日志落地。

## V2（Phase 2）

主题：补控制能力与自诊断能力。

核心交付：
- 简化 WS 控制平面 v1。
- 最小 Web 控制台（状态页）。
- `doctor` 命令（配置/渠道/模型/权限检查）。
- 浏览器自动化最小闭环（Playwright skills 作为补充路径）。
- Discord 会话管理（`/new`、`/sessions`、`/switch`、`/reset` 仅影响当前会话）。
- Codex 终端协作闭环（过程播报 + 完整输出落盘 + 可复盘证据）。
- SQLite 存储升级（会话/记忆/审计索引统一落库，提供基础查询与导出）。
- 发布升级说明模板（待补）。

## V3（Phase 3）

主题：安全、稳定性和运行时骨架硬化。

核心交付：
- 最小安全验证与 allowlist 强化。
- `exec` 风险控制强化。
- 长稳运行与异常恢复的工程化入口预留。
- Subagent 智能编排与结果管理。
- 最小路由抽象，为后续多渠道扩展留接口。
- runtime 装配统一，避免 CLI 与 Gateway 漂移。

## V4（Phase 4，可选）

主题：扩展能力。

候选项：
- 新渠道。
- 更细粒度策略系统。
- 更完整控制台。
- 自动化扩展（webhook、动态 cron）。
- 插件系统与节点能力（仅在确有需求时再评估）。

## 4. 非目标

当前明确不做：
- WhatsApp。
- 多租户。
- 与 OpenClaw 配置或协议完全兼容。
- 在稳定性验证数据不足前引入复杂插件系统。
- 在缺少恢复、长跑和验收数据前继续大面积铺功能面。

## 5. 测试优先级

优先测试：
1. Discord 渠道与会话。
2. 工具系统（尤其 `exec`、`message`、Web 工具）。
3. 控制平面与 Web 控制台。
4. SQLite 存储与导出。
5. Subagent 生命周期。

## 6. 近期执行原则

本轮收口记录仍以 `docs/roadmap/FUANBOT_OPENCLAW_2_WEEK_REFACTOR_PLAN_20260306.md` 为准。

执行原则：
- 先修结构，再扩功能。
- 先统一运行时，再加新入口。
- 先补回归测试，再声明完成。
- Phase 3 收口后，优先做稳定性验收，再评估是否进入 Phase 4。
