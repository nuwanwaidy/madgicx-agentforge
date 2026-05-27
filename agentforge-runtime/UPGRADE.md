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

## Releases

`agentforge` (CLI) and `agentforge-runtime` ship from the same monorepo. Tags
trigger both via the release matrix at `.github/workflows/release.yml`. Tag
formats:

- `cli-vX.Y.Z` — publishes `agentforge` X.Y.Z to PyPI.
- `runtime-vX.Y.Z` — publishes `agentforge-runtime` X.Y.Z to PyPI.

Policy:

- **Lockstep major.** CLI 1.x is guaranteed to work with runtime 1.y.
- **Independent minor/patch within a major.** Either side can ship a minor/patch
  independently.
- **Patch releases are paired.** Even when only one side changed, both packages
  ship a patch on the same tag — simpler compatibility matrix, no drift.

See `agentforge/cli/version_check.py` (B3) for the scaffold-time compatibility
warning. See the CLI's `__compatible_runtime__` constant and the runtime's
`__compatible_cli__` constant for the floor/ceiling on each side.

## Publishing to an internal index (Nexus / Artifactory / devpi)

The release flow is **build once, publish anywhere**. The public GitHub Actions
workflow (`.github/workflows/release.yml`) builds wheel + sdist on a
`runtime-v*` tag, uploads them as a workflow artifact named
`agentforge-runtime-dist`, and (by default) publishes to PyPI via OIDC trusted
publishing.

To mirror the same artifacts to an internal index — either alongside PyPI or
instead of it — call `agentforge-runtime/scripts/publish_package.py` with your
index URL. Same script, any twine-compatible index.

### Public + internal (alongside)

Keep PyPI publishing on (default), then add a downstream job in your
internal CI (Argo / Jenkins / GitLab CI) that:

1. Watches GitHub Releases or the `agentforge-runtime-dist` workflow artifact.
2. Downloads the artifact (the built wheel + sdist).
3. Runs from inside your VPN:

   ```bash
   export TWINE_USERNAME=your-nexus-user
   export TWINE_PASSWORD=$NEXUS_TOKEN
   python agentforge-runtime/scripts/publish_package.py \
       --repo-url https://nexus.your-org/repository/pypi-hosted/ \
       --dist-dir ./downloaded-dist
   ```

### Internal only (no PyPI)

Fork or import this repo into your internal git. Either:

- **Disable PyPI publishing** by setting the GitHub Actions repository variable
  `PUBLISH_TO_PYPI=false` (`Settings → Secrets and variables → Actions →
  Variables`). The build step still runs and uploads artifacts; the PyPI step
  is skipped.
- **Or delete `release.yml` entirely** and orchestrate the build via your
  internal CI (Argo workflow, Jenkins pipeline, etc.). The build is plain
  `python -m build` inside `agentforge-runtime/`; the publish is the script
  above pointed at your Nexus.

### Argo example

```yaml
- name: build
  template: build-wheel
  arguments:
    parameters:
      - {name: ref, value: "{{workflow.parameters.tag}}"}

- name: publish-nexus
  template: run-script
  arguments:
    parameters:
      - name: cmd
        value: |
          python agentforge-runtime/scripts/publish_package.py \
            --repo-url https://nexus.example/repository/pypi-hosted/ \
            --skip-existing
      - {name: env, value: "TWINE_USERNAME,TWINE_PASSWORD"}
```

Auth is twine-standard: `TWINE_USERNAME` + `TWINE_PASSWORD` from a secret store
(Argo secrets, Vault, etc.). For token-based registries use the literal
`TWINE_USERNAME=__token__` + the token as the password.

The script is a thin wrapper (~30 lines) — read
`agentforge-runtime/scripts/publish_package.py` if you need to customize
behavior (extra repos, signing, attestations, etc.).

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

