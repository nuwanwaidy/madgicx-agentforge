# agentforge-runtime

Runtime library for projects scaffolded by [AgentForge](https://github.com/Madgicx/madgicx-agentforge).

Projects scaffolded by AgentForge import their base classes, LLM provider factory, and
shared utilities from this package. Keeping these modules in a versioned library lets
scaffolded projects pick up bug fixes via `pip install -U agentforge-runtime` instead
of regenerating the scaffold.

## Install

Published to the Madgicx Nexus index, not PyPI:

```bash
pip install --extra-index-url https://nexus.tools.madgicx.com/repository/pypi/simple/ agentforge-runtime
```

## Layout

- `agentforge_runtime.agents` — `BaseAgent`, `AgentRegistry`.
- `agentforge_runtime.llm` — provider factory (added in B2).
- `agentforge_runtime.observability`, `.security`, ... — migrated module-by-module.

## Versioning and compatibility

This package follows independent SemVer relative to the AgentForge CLI: the major
version of `agentforge-runtime` must match the CLI's declared compatible runtime
major. See [`UPGRADE.md`](./UPGRADE.md) for the pinning policy and upgrade cadence.

## License

MIT.
