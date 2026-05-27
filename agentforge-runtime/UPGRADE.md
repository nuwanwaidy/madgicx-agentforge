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
trigger both via a release matrix. Policy:

- **Lockstep major.** CLI 1.x is guaranteed to work with runtime 1.y.
- **Independent minor/patch within a major.** Either side can ship a minor/patch
  independently.
- **Patch releases are paired.** Even when only one side changed, both packages
  ship a patch on the same tag — simpler compatibility matrix, no drift.

See `agentforge/cli/version_check.py` (B3) for the scaffold-time compatibility
warning. See the CLI's `__compatible_runtime__` constant and the runtime's
`__compatible_cli__` constant for the floor/ceiling on each side.
