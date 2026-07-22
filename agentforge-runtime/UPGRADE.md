# LangChain Pinning + Upgrade Policy

`agentforge-runtime` pins `langchain-core` to a single major:

```
langchain-core>=0.3.0,<0.4.0
```

This is intentional. LangChain ships breaking changes between 0.x minors, and the
provider factory in `agentforge_runtime.llm` is a deliberately shallow wrapper —
it surfaces LangChain breakage to the caller rather than absorbing it. A floating
pin would let upstream breakage silently flow into every scaffolded project.

## Upgrade cadence

- **Quarterly review.** Open an issue, evaluate the diff, bump the upper bound
  and rev the runtime minor.
- **Emergency security.** Treat security advisories as out-of-band: cherry-pick
  the fix, bump the patch.
- **Major LangChain bumps** (0.x -> 1.0, 1.x -> 2.0, etc.) require a coordinated
  AgentForge CLI release (the CLI's templates may reference newly-removed APIs).

## Canary CI

`.github/workflows/langchain-canary.yml` runs daily, installs `langchain-core`
at the latest published version alongside the pinned deps, and runs the runtime
test suite. A failure opens an issue against this repo. The canary does NOT gate
PR merges or releases — it surfaces upstream breakage early so the upgrade can be
planned, not forced.

## Known upstream defects we compensate for

The factory is a shallow wrapper by design and surfaces LangChain breakage rather
than absorbing it. Each exception to that rule is listed here with the condition
that retires it, so a patch against upstream internals cannot become permanent by
default.

### `langchain-anthropic` discards Anthropic's reasoning-token count

- **Defect.** `_create_usage_metadata` never builds `output_token_details`, so
  `Usage.output_tokens_details.thinking_tokens` is dropped on both the streaming
  and non-streaming paths. `Capabilities(supports_reasoning=True)` for Anthropic
  would otherwise be a promise `NormalizedUsage` cannot keep.
- **Affected.** Every released version — verified on 0.3.22 (last 0.3.x, our
  ceiling under `langchain-core<0.4.0`) and 1.4.8. No pin bump fixes it.
- **Silent by construction.** `OutputTokenDetails` is `total=False`, so the
  omission is schema-legal and reads back as `0`. Heavy reasoning is
  indistinguishable from none.
- **Compensation.** `agentforge_runtime/llm/_anthropic_usage.py` wraps the
  upstream function when an Anthropic model is built, delegating all existing
  arithmetic and only appending `output_token_details.reasoning`.
- **Retire it when.** `tests/test_anthropic_usage_shim.py::test_upstream_still_drops_the_reasoning_count`
  fails — that means upstream populates the key, and the shim, its call site in
  `factory.py`, and the test module should all be deleted. A sibling guard fails
  if the private symbol is renamed instead.
- **Reported upstream.** `docs/upstream/langchain-anthropic-reasoning-tokens.md`
  (filing-ready, includes a verified patch).

> The shim's guards need the provider installed, so `runtime-ci.yml` installs
> `langchain-anthropic` as a test-only dep. Without it they skip and stop
> signalling.

## Releases

`agentforge-runtime` is released to the Madgicx Nexus index via
[release-please](https://github.com/googleapis/release-please). The CLI
(`agentforge`) is git-installed per project policy and is not published.

The flow (`.github/workflows/release.yml`, runs on a `self-hosted` runner):

1. Conventional-commit messages on `main` (`feat:`, `fix:`, etc.) accrue into a
   release PR that release-please opens and keeps up to date — it bumps the
   version in `agentforge-runtime/pyproject.toml` and updates the changelog.
2. Merging that PR tags the release (`runtime-vX.Y.Z`) and creates the GitHub
   release.
3. On release creation the workflow runs `uv build` + `uv publish --publish-url
   "$NEXUS_REPOSITORY_URL"` inside `agentforge-runtime/`, uploading to the Madgicx
   Nexus hosted index.

Config lives at the repo root: `release-please-config.json` +
`.release-please-manifest.json` (component `runtime`, release-type `python`).
This mirrors the release setup in `madgicx-tools-registry` and the other Madgicx
service repos.

### Secrets

The publish step uses the org-level GitHub Actions secrets `NEXUS_REPOSITORY_URL`,
`NEXUS_USERNAME`, and `NEXUS_PASSWORD` (set by devops — same names the other
Madgicx repos use). The
release-please step itself only needs the built-in `GITHUB_TOKEN`, so the release
PR and tag are created even before the Nexus secrets exist; only the `uv publish`
step fails until they're set. Re-run that job once the secrets land.

### Consuming the runtime

Generated projects pull the runtime from Nexus automatically — the scaffold's
`requirements.txt` carries `--extra-index-url
https://nexus.tools.madgicx.com/repository/pypi/simple/` and (for uv) the
`pyproject.toml` declares the `madgicx-nexus` index under `[tool.uv.sources]`.
To install manually:

```bash
pip install --extra-index-url https://nexus.tools.madgicx.com/repository/pypi/simple/ agentforge-runtime
```

## Adopting the runtime in an existing flat-copy scaffold

Projects scaffolded before runtime_mode landed (or with `runtime_mode: vendored`)
carry the full module bodies inline. To adopt the runtime SDK without
regenerating the project:

1. **Pin the runtime in `requirements.txt` (and `pyproject.toml` if present):**
   ```
   agentforge-runtime>={major}.{minor}.0,<{major+1}.0.0
   ```
   Use the same floor your scaffold was generated against — check
   `.agentforge-version` if present.

2. **Replace the following module bodies with re-export stubs**, one at a time,
   running your test suite after each:

   | Scaffolded path                                  | Linked-mode stub                                                                 |
   |--------------------------------------------------|----------------------------------------------------------------------------------|
   | `backend/agents/base_agent.py`                   | `from agentforge_runtime.agents.base_agent import BaseAgent`                     |
   | `backend/agents/registry.py`                     | `from agentforge_runtime.agents.registry import AgentRegistry` + keep `VALID_INTENTS` |
   | `backend/llm/factory.py`                         | `from agentforge_runtime.llm.factory import *`                                   |
   | `backend/graph/state.py`                         | `from agentforge_runtime.state import AgentState`                                |
   | `backend/services/mcp_client.py`                 | `from agentforge_runtime.services.mcp_client import get_mcp_tools`               |
   | `backend/security/prompt_secret_scanner.py`      | `from agentforge_runtime.security.prompt_secret_scanner import *`                |
   | `backend/security/sanitizer.py`                  | `from agentforge_runtime.security.sanitizer import sanitize_for_log, pseudonymize_ip` |
   | `backend/observability/logging.py`               | wire `configure_logging(project_name, context_fields, structured=True/False)` then re-export `RequestContext`, `get_logger`, `log_*` |
   | `backend/observability/tracing.py`               | `configure_langfuse(...)` + `make_traced_runner(workflow_getter, project_name)`  |
   | `backend/middleware/logging_middleware.py`       | swap inline imports to `agentforge_runtime.observability` + `.security.sanitizer` |

3. **Verify imports**: every place that does `from observability.logging import RequestContext`
   continues to work because the linked stubs re-export the same symbols.

4. **Run your full test suite** and your local dev server. The dynamic
   `RequestContext.get_<field>()` accessors (e.g. `get_user_id()`) keep working
   because the runtime's `RequestContext` metaclass resolves them generically.

5. **Optional**: regenerate the scaffold with the current CLI to pick up
   ancillary template changes outside this migration (only the imports above are
   strictly required).

Migration is safe to do incrementally — every stub can ship as a separate
commit. Pure-vendored projects continue to be supported indefinitely by setting
`runtime_mode: vendored` (or `runtime_overrides` per-module) in `project.yaml`.

