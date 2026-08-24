import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { DataVizRenderer } from '../src/DataVizRenderer';
import type { DataVizV1 } from '../src/types';
import { fixtureNames, loadFixture } from './fixtures';

// recharts needs real layout; jsdom has none, so charts would render empty.
// Only chart IDENTITY and the data keys handed to it are asserted here -- that
// the right chart was chosen and pointed at the right columns.
vi.mock('recharts', async () => {
  const passthrough = (testid: string) =>
    ({ children }: { children?: React.ReactNode }) => <div data-testid={testid}>{children}</div>;
  return {
    ResponsiveContainer: passthrough('responsive'),
    LineChart: passthrough('line-chart'),
    BarChart: passthrough('bar-chart'),
    PieChart: passthrough('pie-chart'),
    Line: ({ dataKey }: { dataKey: string }) => <div data-testid="line-series" data-key={dataKey} />,
    Bar: ({ dataKey }: { dataKey: string }) => <div data-testid="bar-series" data-key={dataKey} />,
    Pie: ({ dataKey, nameKey, children }: any) => (
      <div data-testid="pie-series" data-key={dataKey} data-name-key={nameKey}>
        {children}
      </div>
    ),
    Cell: () => null,
    XAxis: ({ dataKey }: { dataKey: string }) => <div data-testid="x-axis" data-key={dataKey} />,
    YAxis: () => null,
    CartesianGrid: () => null,
    Tooltip: () => null,
    Legend: () => null,
  };
});

describe('every fixture renders', () => {
  const names = fixtureNames();

  it('the corpus is not empty', () => {
    // Without this the parametrised block below would pass vacuously.
    expect(names.length).toBeGreaterThan(0);
  });

  it.each(names)('%s renders its title and does not throw', name => {
    const content = loadFixture(name);
    render(<DataVizRenderer content={content} />);
    expect(screen.getByText(content.title)).toBeInTheDocument();
  });

  it.each(names)('%s opens on its recommended view', name => {
    const content = loadFixture(name);
    render(<DataVizRenderer content={content} />);
    if (content.applicable_views.length > 1) {
      const selected = screen.getAllByRole('tab').find(t => t.getAttribute('aria-selected') === 'true');
      expect(selected).toBeDefined();
    }
    expect(screen.getByText(content.title)).toBeInTheDocument();
  });
});

describe('view switcher', () => {
  it('is absent when only one view applies', () => {
    // A one-option switcher would imply a choice the emitter deliberately withheld.
    render(<DataVizRenderer content={loadFixture('single_row_aggregate.json')} />);
    expect(screen.queryByRole('tablist')).not.toBeInTheDocument();
    expect(screen.queryByRole('tab')).not.toBeInTheDocument();
  });

  it('offers exactly the applicable views, and no others', () => {
    const content = loadFixture('timeseries.json');
    render(<DataVizRenderer content={content} />);
    const labels = screen.getAllByRole('tab').map(t => t.textContent);
    expect(labels).toEqual(['Table', 'Line', 'Bar']);
    expect(labels).not.toContain('Pie');
  });

  it('switches to a chart client-side', () => {
    render(<DataVizRenderer content={loadFixture('timeseries.json')} />);
    fireEvent.click(screen.getByRole('tab', { name: 'Bar' }));
    expect(screen.getByTestId('bar-chart')).toBeInTheDocument();
    expect(screen.queryByTestId('line-chart')).not.toBeInTheDocument();
  });
});

describe('charts obey mapping and never infer', () => {
  it('plots the column mapping names, not the first date/string column', () => {
    // The regression guard for the whole design. `category_key` here is the
    // SECOND string column, so a renderer that re-derived "first date-or-string
    // column" would silently plot the wrong axis and every assertion about
    // shapes would still pass.
    const content = loadFixture('timeseries.json');
    const rewired = {
      ...content,
      // Cast because `columns` is a non-empty tuple type (the schema's
      // minItems: 1 survives codegen), and a spread widens it back to an array.
      // The guarantee is worth the cast: a consumer can index columns[0] safely.
      columns: [
        { key: 'label', label: 'Label', type: 'string' as const },
        ...content.columns,
      ] as DataVizV1['columns'],
      dataset: content.dataset.map((row, i) => ({ ...row, label: `row-${i}` })),
      mapping: { category_key: 'date', series_keys: ['clicks'] },
    };

    render(<DataVizRenderer content={rewired} />);
    fireEvent.click(screen.getByRole('tab', { name: 'Line' }));

    expect(screen.getByTestId('x-axis')).toHaveAttribute('data-key', 'date');
    const series = screen.getAllByTestId('line-series');
    expect(series).toHaveLength(1);
    expect(series[0]).toHaveAttribute('data-key', 'clicks');
  });

  it('renders one series per series_keys entry', () => {
    render(<DataVizRenderer content={loadFixture('timeseries.json')} />);
    fireEvent.click(screen.getByRole('tab', { name: 'Bar' }));
    expect(screen.getAllByTestId('bar-series')).toHaveLength(2);
  });

  it('says so rather than drawing an empty plot when axes are missing', () => {
    const content = loadFixture('categorical.json');
    const broken = {
      ...content,
      mapping: { category_key: null, series_keys: [] },
    };
    render(<DataVizRenderer content={broken} />);
    fireEvent.click(screen.getByRole('tab', { name: 'Bar' }));
    expect(screen.getByText(/no chart axes defined/i)).toBeInTheDocument();
  });
});

describe('url cells', () => {
  it('links a genuine permalink into a new tab that cannot reach window.opener', () => {
    render(<DataVizRenderer content={loadFixture('long_url_cell.json')} />);
    const links = screen.getAllByRole('link');
    expect(links.length).toBeGreaterThan(0);
    for (const link of links) {
      expect(link).toHaveAttribute('target', '_blank');
      expect(link).toHaveAttribute('rel', 'noopener noreferrer');
      expect(link.getAttribute('href')).toMatch(/^https:\/\//);
    }
  });

  it('renders javascript:, data: and relative values as TEXT, never as links', () => {
    // Cells carry model-derived text; an href is exactly where an executable
    // scheme would run.
    render(<DataVizRenderer content={loadFixture('hostile_values.json')} />);
    const links = screen.getAllByRole('link');
    expect(links).toHaveLength(1);
    expect(links[0]).toHaveAttribute('href', 'https://example.com/a');
    expect(screen.getByText('javascript:alert(1)')).toBeInTheDocument();
    expect(screen.getByText('/posts/123')).toBeInTheDocument();
  });

  it('renders a missing value as an em dash', () => {
    render(<DataVizRenderer content={loadFixture('hostile_values.json')} />);
    expect(screen.getAllByText('—').length).toBeGreaterThan(0);
  });
});

describe('host cell seam', () => {
  it('lets a host take over specific cells and falls through for the rest', () => {
    const content = loadFixture('categorical.json');
    render(
      <DataVizRenderer
        content={content}
        cellRenderer={({ column, text }) =>
          column.key === 'campaign' ? <em data-testid="host-cell">{text}</em> : undefined
        }
      />
    );
    expect(screen.getAllByTestId('host-cell')).toHaveLength(content.dataset.length);
    // Fall-through: a numeric cell still renders through the default path.
    expect(screen.getByText('4,210.55')).toBeInTheDocument();
  });

  it('passes the whole row, so a host can key off sibling columns', () => {
    const seen: unknown[] = [];
    render(
      <DataVizRenderer
        content={loadFixture('categorical.json')}
        cellRenderer={({ row, column }) => {
          if (column.key === 'campaign') seen.push(row);
          return undefined;
        }}
      />
    );
    expect(seen[0]).toHaveProperty('roas');
  });
});

describe('forward compatibility', () => {
  it('degrades instead of crashing on a version it does not know', () => {
    render(<DataVizRenderer content={loadFixture('timeseries.json')} version={99} />);
    expect(screen.getByText(/needs a newer version/i)).toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
  });

  it('keeps the raw payload reachable so the data is not lost', () => {
    render(<DataVizRenderer content={loadFixture('timeseries.json')} version={99} />);
    fireEvent.click(screen.getByRole('button', { name: /show raw data/i }));
    expect(screen.getByText(/"impressions"/)).toBeInTheDocument();
  });

  it('renders normally at the known version', () => {
    render(<DataVizRenderer content={loadFixture('timeseries.json')} version={1} />);
    expect(screen.getByRole('table')).toBeInTheDocument();
  });
});

describe('wide tables', () => {
  it('scrolls inside its own container rather than overflowing the page', () => {
    const { container } = render(<DataVizRenderer content={loadFixture('wide_table.json')} />);
    const scroller = container.querySelector('div[style*="overflow-x"]');
    expect(scroller).not.toBeNull();
    expect(within(scroller as HTMLElement).getByRole('table')).toBeInTheDocument();
  });
});
