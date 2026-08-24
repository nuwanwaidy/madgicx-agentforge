import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { Column, DataVizV1, ViewType } from './types';

type ChartViewProps = {
  readonly content: DataVizV1;
  /** Never 'table' -- TableView handles that. */
  readonly view: Exclude<ViewType, 'table'>;
};

const CHART_HEIGHT = 300;

/**
 * Series colours, read from CSS custom properties so a host can retheme the
 * charts with the same mechanism it uses for everything else in the package.
 * recharts needs concrete colour strings, not `var(...)` -- resolve at render.
 */
const SERIES_TOKENS = [
  '--mwr-series-1',
  '--mwr-series-2',
  '--mwr-series-3',
  '--mwr-series-4',
  '--mwr-series-5',
  '--mwr-series-6',
] as const;

/** Values used when there is no document to read from (SSR, jsdom without CSS). */
const SERIES_FALLBACK = ['#2563eb', '#16a34a', '#f59e0b', '#dc2626', '#7c3aed', '#0891b2'];

const seriesColour = (index: number): string => {
  const fallback = SERIES_FALLBACK[index % SERIES_FALLBACK.length] ?? '#2563eb';
  if (typeof window === 'undefined' || typeof getComputedStyle !== 'function') return fallback;

  const token = SERIES_TOKENS[index % SERIES_TOKENS.length];
  if (!token) return fallback;
  const resolved = getComputedStyle(document.documentElement).getPropertyValue(token).trim();
  return resolved || fallback;
};

/**
 * Renders the dataset as a line, bar or pie chart.
 *
 * AXES COME FROM `content.mapping`, NEVER FROM INFERENCE. It would be easy to
 * pick "the first date-or-string column" and "every numeric column" here, and
 * that is exactly what must not happen: those are rules, a second renderer in
 * another language would have to reproduce them exactly, and the moment the two
 * disagree the same payload draws two different charts with nothing failing.
 * The emitter decides; this draws what it decided.
 *
 * A payload offering a chart without naming its axes is a malformed payload,
 * and renders as an explicit message rather than an empty plot.
 */
export const ChartView = ({ content, view }: ChartViewProps) => {
  const { category_key: categoryKey, series_keys: seriesKeys } = content.mapping;

  if (!categoryKey || seriesKeys.length === 0) {
    return (
      <p style={{ color: 'var(--mwr-text-muted)', fontSize: '13px', padding: '12px' }}>
        This data has no chart axes defined, so only the table view is available.
      </p>
    );
  }

  const labelOf = (key: string): string =>
    content.columns.find((column: Column) => column.key === key)?.label ?? key;

  if (view === 'pie') {
    // A pie shows one series: parts of a single whole. Additional series would
    // be separate wholes and cannot share the same circle.
    const valueKey = seriesKeys[0];
    if (!valueKey) return null;

    return (
      <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
        <PieChart>
          <Pie data={content.dataset} dataKey={valueKey} nameKey={categoryKey} label>
            {content.dataset.map((_row, index) => (
              <Cell key={index} fill={seriesColour(index)} />
            ))}
          </Pie>
          <Tooltip />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    );
  }

  const Chart = view === 'line' ? LineChart : BarChart;

  return (
    <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
      <Chart data={content.dataset}>
        <CartesianGrid strokeDasharray="3 3" stroke="var(--mwr-border-subtle)" />
        <XAxis dataKey={categoryKey} tick={{ fontSize: 12 }} />
        <YAxis tick={{ fontSize: 12 }} />
        <Tooltip />
        <Legend />
        {seriesKeys.map((key, index) =>
          view === 'line' ? (
            <Line
              key={key}
              type="monotone"
              dataKey={key}
              name={labelOf(key)}
              stroke={seriesColour(index)}
              dot={false}
            />
          ) : (
            <Bar key={key} dataKey={key} name={labelOf(key)} fill={seriesColour(index)} />
          )
        )}
      </Chart>
    </ResponsiveContainer>
  );
};
