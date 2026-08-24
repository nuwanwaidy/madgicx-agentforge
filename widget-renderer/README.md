# @madgicx/widget-renderer

Renders a widget payload. No chat, no network, no design system.

An agent that computes something usually needs to show it. The backend emits a **WidgetSpec**
— a payload conforming to a versioned JSON Schema — and this package draws it. Neither side
knows anything about the other beyond that schema.

```tsx
import { DataVizRenderer } from '@madgicx/widget-renderer';
import '@madgicx/widget-renderer/tokens.css';

<DataVizRenderer content={payload} />
```

That is the whole integration. `payload` is whatever your backend returned.

---

## Try it without writing anything

Two ways to look at real output. Both run from this directory after `npm install`.

### The gallery — every shape at once

```bash
npm run storybook        # http://localhost:6008
```

One story per fixture in [`../widget-schemas/tests/fixtures/`](../widget-schemas/tests/fixtures),
generated at build time. Adding a fixture adds a story; there is no list to maintain.

Worth clicking through, because each story exists for a reason:

| Story | What it demonstrates |
|---|---|
| **Time Series** | ≥2 rows and a real date column, so Line is offered |
| **Categorical** | Bar is offered, Line is **not** — no date axis to imply continuity |
| **Pie Shape** | one metric, one category: parts of a single whole |
| **Single Row Aggregate** | table and **no switcher** — see below |
| **Wide Table** | ten columns scroll inside their own box, not the page |
| **Long Url Cells** | permalinks truncate with a tooltip instead of shoving columns off-screen |
| **Hostile Values** | only the `https` row is a link; `javascript:`, `data:` and relative paths are text |
| **Backend Emitted Bid Multiplier** | a payload from a backend with no frontend at all |
| **Unsupported Version** | an unknown version degrades instead of crashing |
| **With Host Cell Renderer** | a product injecting its own cell rendering |

**Single Row Aggregate is a regression case, not a demo.** One row of spend / roas / ctr used
to earn a Bar chart — one bar per *metric*, putting dollars, a ratio and a count on one axis.
That is a stat line, not a comparison. It must render a table with no switcher.

The gallery deliberately loads **only this package's `tokens.css`** and no design-system theme,
because that is the host configuration that fails silently (see *Theming*).

### The sandbox — your own payload

```bash
npm run demo             # http://localhost:5180
```

Paste a payload on the left, see it rendered on the right. Or point the URL box at a running
service — `http://localhost:8000/segments/widget` — and fetch. This is the fastest way for a
backend team to see their own data drawn before they own any frontend. (A cross-origin fetch
needs CORS allowed on that service; the page says so when it fails.)

[`examples/standalone/main.tsx`](examples/standalone/main.tsx) is also the smallest complete
example of hosting the package.

---

## Using it in an app

```bash
npm install @madgicx/widget-renderer
```

`react`, `react-dom` and `recharts` are **peer dependencies** — the host supplies them, so
there is never a second copy of React in the bundle.

### Rendering host-specific cells

A generic package must not know about your product. `cellRenderer` is the seam: return
`undefined` to fall through to the default, so you only handle the cells you care about.

```tsx
<DataVizRenderer
  content={payload}
  cellRenderer={({ column, row, value, text }) =>
    column.key === 'ad_id' ? <AdPreviewCell adId={String(value)} label={text} /> : undefined
  }
/>
```

The callback receives the whole `row`, so a cell can key off a sibling column.

### Theming

The package ships fallback values for every custom property it uses. Override any of them by
declaring the same property at a higher scope — normal cascade, nothing to configure:

```css
:root { --mwr-accent: #7c3aed; }
```

Tokens: `--mwr-surface`, `--mwr-surface-muted`, `--mwr-border`, `--mwr-border-subtle`,
`--mwr-text`, `--mwr-text-muted`, `--mwr-accent`, `--mwr-series-1` … `--mwr-series-6`.
Dark mode follows `prefers-color-scheme` unless the host sets `data-theme`.

**Why fallbacks exist at all.** The renderers this package descends from used custom
properties defined in a design system's *SCSS theme* — not in its shipped CSS. A host that
loaded the CSS but not the theme rendered invisible controls and transparent borders, with no
error anywhere. Silent breakage is worse than loud breakage, so every token has a value here.

---

## Things the renderer deliberately does not do

**It does not infer chart axes.** `mapping.category_key` and `mapping.series_keys` name them,
and the renderer plots exactly those. Picking "the first date-or-string column" is about six
lines of rules — and a second renderer in another language would have to reproduce them
*exactly*, forever. The moment two renderers disagree, the same payload draws two different
charts and nothing fails. The emitter decides once.

**It does not recompute `applicable_views`.** Which views a dataset honestly supports encodes
judgements that cannot be re-derived from shape alone. The switcher offers exactly what the
payload lists, and is hidden entirely when only one view applies.

**It does not link every string that looks like a URL.** Cells carry model-derived text and an
`href` is exactly where an executable scheme would run, so only `http` and `https` become
links — `javascript:`, `data:` and relative paths render as plain text. Links carry
`rel="noopener noreferrer"`.

**It does not crash on a version it does not know.** An emitter and a renderer are separately
deployed, so a producer will eventually be newer than the page rendering its output. An
unknown `version` shows a message with the raw payload still reachable.

---

## Development

```bash
npm install
npm test          # vitest, driven by the shared fixture corpus
npm run typecheck
npm run build     # library build + declarations + tokens.css
```

Types under `src/generated/` are **generated** from the canonical JSON Schemas in
[`../widget-schemas/`](../widget-schemas) and committed. Never edit them — CI regenerates and
fails on any diff. Change the schema instead, then run `npm run codegen` in `widget-schemas/`.

Emitting payloads from Python is documented in
[`../widget-schemas/README.md`](../widget-schemas/README.md).
