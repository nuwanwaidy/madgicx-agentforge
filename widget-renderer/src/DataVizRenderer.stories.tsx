import type { Meta, StoryObj } from '@storybook/react';
import { DataVizRenderer } from './DataVizRenderer';
import type { DataVizV1 } from './types';

/**
 * One story per fixture, discovered at build time.
 *
 * `import.meta.glob` with `eager` inlines every fixture JSON, so adding a file
 * to the shared corpus adds a visual case with no edit here. The corpus is the
 * same one the schema tests and the renderer tests use -- a payload that is
 * valid, renderable and *looks* right is checked against one set of files.
 */
const fixtureModules = import.meta.glob('../../widget-schemas/tests/fixtures/*.json', {
  eager: true,
}) as Record<string, { default: DataVizV1 }>;

const fixtures: Record<string, DataVizV1> = Object.fromEntries(
  Object.entries(fixtureModules).map(([path, module]) => [
    path.split('/').pop()!.replace('.json', ''),
    module.default,
  ])
);

const meta: Meta<typeof DataVizRenderer> = {
  title: 'DataViz/Fixtures',
  component: DataVizRenderer,
};

export default meta;
type Story = StoryObj<typeof DataVizRenderer>;

const storyFor = (name: string): Story => ({
  args: { content: fixtures[name]! },
});

/** A genuine time series: >=2 rows and a real date axis, so Line is offered. */
export const TimeSeries = storyFor('timeseries');

/** Category + metric: Bar is offered, Line is not (no date axis to imply continuity). */
export const Categorical = storyFor('categorical');

/** Exactly one numeric and one string column: parts of one whole, so Pie applies. */
export const PieShape = storyFor('pie_shape');

/**
 * REGRESSION CASE, not a hypothetical. One row of spend / roas / ctr.
 *
 * An earlier revision of the rules had no row-count check and offered a Bar
 * chart here -- one bar per metric, putting dollars, a ratio and a count on one
 * axis. Expect a table and NO view switcher.
 */
export const SingleRowAggregate = storyFor('single_row_aggregate');

/** Ten columns: the table must scroll inside its own box, not the page. */
export const WideTable = storyFor('wide_table');

/** Long permalinks: truncated with a tooltip rather than pushing columns off-screen. */
export const LongUrlCells = storyFor('long_url_cell');

/**
 * Adversarial values. Only the https row should be a link; `javascript:`,
 * `data:` and the relative path must render as plain text, and the null cells
 * as em dashes.
 */
export const HostileValues = storyFor('hostile_values');

/**
 * THE ADOPTION PROOF, rendered.
 *
 * This payload was produced by widget-schemas/examples/backend_emitter.py -- a
 * FastAPI-style service with no frontend, importing only agentforge_runtime.
 * It reaches this gallery without a single renderer-side special case, which is
 * the whole claim: a backend team emits, a frontend draws, neither knows the
 * other. Same shape a bidmultiplier segment table would have.
 */
export const BackendEmittedBidMultiplier = storyFor('backend_bid_multiplier');

/** Forward compatibility: an unknown version degrades, keeping the data reachable. */
export const UnsupportedVersion: Story = {
  args: { content: fixtures['timeseries']!, version: 99 },
};

/**
 * The host cell seam: how a product injects its own cell rendering without any
 * of that behaviour entering this package.
 */
export const WithHostCellRenderer: Story = {
  args: {
    content: fixtures['categorical']!,
    cellRenderer: ({ column, text }) =>
      column.key === 'campaign' ? (
        <span style={{ fontWeight: 600, color: 'var(--mwr-accent)' }}>{text}</span>
      ) : undefined,
  },
};
