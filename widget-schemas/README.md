# widget-schemas

The canonical definition of what an AgentForge widget payload looks like.

A widget payload is a **WidgetSpec**: a schema-conformant object an agent emits so a
frontend can render it. It is framework-level and stands alone — it does not belong to a
conversation and does not require a Message. A **WidgetRecord** is something narrower: a
WidgetSpec that `madgicx-chat-agent-v2` has persisted and attached to a Message. Chat's own
`CONTEXT.md` still carries the older, Message-bound definition of "Widget"; that will be
reconciled when chat adopts this package.

## The schemas are canon

`schemas/**/*.schema.json` is the only hand-authored definition. Both language bindings are
**generated** from it, and each lands inside the package that ships it:

- `../agentforge-runtime/agentforge_runtime/widgets/generated/` — Pydantic v2 models
- `../widget-renderer/src/generated/` — TypeScript types

They do not live here beside the schemas, and that is not tidiness. A wheel packages only
`agentforge_runtime`, and a published npm package cannot import across a directory boundary
— generated code parked in this directory would be committed, diffed in CI, and then
shipped to nobody.

Neither language may define a shape the other doesn't have. This is deliberate: the
predecessor of this contract was revised once in anger — the `applicable_views` rules agreed
on shapes but not on semantics, and v1 shipped charts that put dollars, a ratio and a count
on the same axis. Generated bindings remove the class of drift where the two sides *think*
they agree.

## Never edit generated/

CI runs `bash scripts/generate.sh && git diff --exit-code -- generated`. A hand edit fails
the build. Regenerate instead:

```bash
npm ci          # once, in this directory
npm run codegen # the Python toolchain is provisioned by the script, pinned
```

A pre-commit hook running `npm run codegen:check` is recommended if you touch schemas often.

## Renderers do not infer

`mapping.category_key` and `mapping.series_keys` name the axes explicitly. A renderer draws
what the payload says and computes nothing — it does not re-derive axes from column types,
and it does not recompute `applicable_views`. That rule is what lets a second renderer (a
Python one, say) be a thin drawing layer rather than a reimplementation that silently
disagrees with the first.

## Emitting a payload

A producer never writes a payload by hand. `build_data_viz` decides which views the data
honestly supports and which columns carry the axes:

```python
from agentforge_runtime.widgets import Column, build_data_viz

widget = build_data_viz(
    title="Bid multiplier by awareness stage",
    rows=segments,
    columns=[
        Column(key="segment", label="Segment", type="string"),
        Column(key="multiplier", label="Multiplier", type="number"),
    ],
)
```

Declare a date column explicitly if the data is a time series. Type inference only ever
produces `string` or `number`, deliberately: a string that happens to parse as a date is
not necessarily a time axis, and mislabelling one is how a Line chart comes to imply a
trend between unrelated things.

`examples/backend_emitter.py` is a runnable end-to-end example for a backend service with
no frontend at all. Its output is checked in as a fixture and rendered in the gallery.

## The fixture corpus earns its keep four times

`tests/fixtures/*.json` feeds:

1. JSON Schema validation
2. the generated Pydantic binding's round-trip tests
3. the TypeScript renderer's tests
4. the Storybook gallery (`cd ../widget-renderer && npm run storybook`)

Adding a fixture adds a case to all four. There is no second list to maintain, and a
payload that is valid but unrenderable cannot hide in the gap between them.
