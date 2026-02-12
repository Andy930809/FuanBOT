# Advanced Feature Todo

This list captures advanced, optional capabilities beyond the core phases.

## Session & Memory
- [ ] Session compaction and summarization for long conversations
- [ ] Session pruning/retention policy (by age or size)
- [ ] Encrypted session storage for sensitive contexts
- [ ] Memory RAG (vector index + retrieval)
- [ ] Memory TTL and automatic cleanup
- [ ] Memory schema versioning and migration

## Deployment & Ops
- [ ] Docker compose for FuanAgent + MCP services
- [ ] Containerized Playwright MCP with persistent browser profile
- [ ] Health checks and readiness probes
- [ ] Structured logging + log rotation

## Scaling & Reliability
- [ ] Session storage backend (SQLite/Postgres)
- [ ] Background job queue for long tasks
- [ ] Retry/backoff policies for tool failures

## Security & Governance
- [ ] Tool execution allowlist/denylist per workspace
- [ ] Secrets management (env + encrypted file)
- [ ] Audit log for tool calls and file writes
