# Schema-first widget framework: JSON Schema canon, generated emitter and renderer

**Status:** proposed (2026-08-24)

**Relates to:** `madgicx-chat-agent-v2` ADR-0012 (widget production & delivery), ADR-0014 §3 (presentation stays in the consumer), ADR-0016 (dataset handles), `madgicx-chat-frontend` ADR-0001 (package-first standalone chat).

## Context

An agent that computes something usually needs to *show* it. Today only one Madgicx surface can:
`madgicx-chat-agent-v2` emits widgets via app-defined widget tools (ADR-0012) and
`@madgicx/chat` renders them. Every other agentic project starts from nothing — `bidmultiplier`,
a FastAPI + AgentForge service with no frontend, reached for notebook-style visualisation because
no shared option existed. AgentForge adoption is growing, so this recurs per team.

What the probe of the existing implementation found (2026-08-24, not assumed):

- **The producing half is already portable.** `widget_tools.py`, `data_viz_views.py`,
  `data_viz_flatten.py`, `data_viz_structural.py`, `column_vocabulary.py` total ~1,440 lines and
  import **nothing** from `app.*` outside their own cluster — only stdlib, `structlog`, `pydantic`.
  The dataset arrives as a value passed in, not imported from chat storage. ADR-0016's dataset-handle
  seam did the decoupling work already.
- **The `data_viz` content schema is product-neutral.** `title` / `dataset` / `columns[{key,label,type}]`
  / `applicable_views` / `recommended_view`. Nothing Meta-specific, nothing message-shaped.
- **The renderers are barely coupled to UIKit.** Across all widget components the UIKit surface is
  `Typography` and `Button`. `ChartView` imports only recharts; `TableView` imports no UIKit at all.
- **Stack homogeneity cannot be assumed.** No Madgicx frontend other than `@madgicx/chat` depends on
  `@madgicx/frontend-uikit`. `madgicx-workspace` is Next + Tailwind + shadcn; the Copilot surfaces are
  bare React + Vite. `madgicx-chat-frontend` ADR-0001 rejected iframes on a shared-stack premise that
  has since partly expired — the workspace embed *is* an iframe.
- **AgentForge has no TypeScript.** Rendering cannot live in `agentforge-runtime`.

## Decision

**1. The widget contract is a set of versioned JSON Schemas, and they are canon.**
Neither language defines the shape. Pydantic models and TypeScript types are both **generated** from
the schemas in CI. A hand-maintained pair kept honest by fixtures was rejected: this contract has
already been revised once in anger (`applicable_views` v1 → v2, after v1 shipped single-row bar charts
mixing dollars and ratios on one axis), and fixtures only catch drift where a fixture exists.

**2. The canon, the codegen, and both published packages live in this repo.**
A team adopting AgentForge gets the emitter and the renderer as one story. `release-please` already
runs per-package `release-type`, so a `node` package sits beside `agentforge-runtime` as config, not
rework. Accepted cost: a JS artifact publishes from a Python repo, and the contract becomes an
AgentForge decision — which would need revisiting if a non-AgentForge emitter ever appears.

**3. Presentation stays in the consumer — extended, not contradicted.**
ADR-0014 §3 put the *capability* in AgentForge and *rendering* in the consumer. This keeps that line:
AgentForge owns the schema and the emitting tools; the npm package is a library a consumer mounts,
never a UI AgentForge serves. It must not depend on `@madgicx/frontend-uikit`, so that a
Next/shadcn or bare-Vite host can use it.

**4. v1 covers `data_viz` only.**
`interactive_selection`'s contract is "clicking re-enters the agent turn" — an assumption a
backend-only consumer cannot satisfy. It stays in `@madgicx/chat`. Write Approval stays out entirely:
ADR-0012 §6 makes it a distinct audited money-gate, and folding it into a generic renderer would undo
that boundary.

**5. Axis mapping is data, not renderer inference.**
The payload names the category column and the series columns (`mapping.category_key`,
`mapping.series_keys`); renderers MUST NOT infer them. Today's TS renderer derives axes from column
types in ~6 lines — rules any second renderer would have to reimplement identically or diverge
silently, which is precisely how `applicable_views` v1 shipped charts mixing dollars and ratios on one
axis. Making the mapping explicit reduces every renderer to a thin drawing layer, which is what keeps
a future pip renderer cheap. The inference rules move into the emitter, unit-tested once.

**6. Chat is not modified by this work.**
`madgicx-chat-agent-v2` and `@madgicx/chat` are frozen for client testing. The producing core is
**copied as the package seed, not moved**; chat keeps its own copy and its SSE delivery, persistence,
and turn re-entry untouched. Migrating chat onto the package — the `cellRenderer` seam for the Meta
ad-preview cells, the UIKit token fallbacks, the generated-model swap — is deferred to a separate
decision once bidmultiplier is working.

## Consequences

- **Two-language drift moves from shapes to logic.** Generated types cannot police
  `compute_applicable_views` — the rules deciding whether a chart is offered at all. Either the
  renderer trusts `applicable_views` and never recomputes it, or the logic is shared as well. v1 takes
  the first: **the renderer trusts the payload and computes nothing.**
- **A widget version is now a cross-repo contract.** The per-widget `version` integer (ADR-0012) has to
  carry a stated compatibility policy — what a renderer does with a version it does not know.
- **`bidmultiplier` is not modified by this work.** The package must be demonstrably adoptable by it;
  adoption is that team's to schedule.
- **The producing core exists in two places until chat migrates.** AgentForge's copy is canonical;
  chat-v2's is frozen. A shared fixture corpus makes drift detectable rather than preventing it. This
  is an accepted, temporary cost of keeping a client-testing-ready service untouched.
- **In v1 chat gains nothing functionally**, so it is correctly off the critical path: it would render
  exactly what it renders today while carrying the regression risk and a publish to every
  `^1.0.x` consumer.
- **The glossary splits.** `CONTEXT.md` defines a Widget as emitted "into a Message" — chat-bound, and
  `bidmultiplier` has no Messages. The schema/spec and the chat-embedded instance need distinct terms.
- A pip-published renderer for backend-only consumers stays possible and is explicitly deferred.

## Alternatives considered

| Option | Reason rejected |
|---|---|
| Leave rendering in `@madgicx/chat`, share nothing | The status quo that sent `bidmultiplier` to notebooks |
| Put rendering in `agentforge-runtime` | No TypeScript surface; contradicts ADR-0014 §3 |
| Standalone `madgicx-widgets` repo | Cleanest ownership, but splits the "get AgentForge, get widgets" story and adds a repo + two pipelines |
| Schemas in `madgicx-chat-frontend` | Stamps the contract chat-owned; every `bidmultiplier` schema change becomes a PR to the chat repo |
| Python (Pydantic) as canon | Makes every renderer second-class to a Python release |
| Hand-maintained both sides + contract tests | Drift caught only where fixtures exist; this contract has already broken once |
