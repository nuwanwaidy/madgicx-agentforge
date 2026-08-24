import { useState } from 'react';
import type { DataVizV1, ViewType } from './types';
import { ChartView } from './ChartView';
import { TableView, type CellRenderer } from './TableView';
import { UnsupportedVersion } from './UnsupportedVersion';

/** Highest payload `version` this package knows how to render. */
export const KNOWN_MAX_VERSION = 1;

const VIEW_LABELS: Record<ViewType, string> = {
  table: 'Table',
  line: 'Line',
  bar: 'Bar',
  pie: 'Pie',
};

type DataVizRendererProps = {
  readonly content: DataVizV1;
  /**
   * Payload version. Separate from `content` because it belongs to the widget
   * envelope, not the content shape -- the host reads it off whatever transport
   * delivered the widget. Defaults to v1 for callers passing bare content.
   */
  readonly version?: number;
  readonly cellRenderer?: CellRenderer;
};

/**
 * Renders a data_viz payload: the recommended view first, with a client-side
 * switcher for the other applicable views.
 *
 * Switching is instant and local -- the whole dataset is already in the payload,
 * which is why it is carried inline. No round trip, no refetch.
 *
 * The switcher appears only when more than one view applies. That is not a
 * cosmetic choice: `applicable_views` is computed by the emitter precisely so a
 * dataset that cannot honestly be charted is never offered a chart, and showing
 * a one-option switcher would imply there was a choice.
 */
export const DataVizRenderer = ({
  content,
  version = KNOWN_MAX_VERSION,
  cellRenderer,
}: DataVizRendererProps) => {
  const [view, setView] = useState<ViewType>(content.recommended_view);

  if (version > KNOWN_MAX_VERSION) {
    return (
      <UnsupportedVersion
        version={version}
        knownMaxVersion={KNOWN_MAX_VERSION}
        payload={content}
      />
    );
  }

  // Defensive, not decorative: a payload whose recommended_view is absent from
  // applicable_views is malformed, and honouring it would render a view the
  // switcher offers no way back from.
  const views = content.applicable_views;
  const activeView = views.includes(view) ? view : views[0] ?? 'table';

  return (
    <figure style={{ margin: 0, color: 'var(--mwr-text)' }}>
      <figcaption
        style={{ fontSize: '14px', fontWeight: 600, marginBottom: '8px' }}
      >
        {content.title}
      </figcaption>

      {views.length > 1 && (
        <div role="tablist" aria-label="View" style={{ display: 'flex', gap: '4px', marginBottom: '8px' }}>
          {views.map(candidate => {
            const selected = candidate === activeView;
            return (
              <button
                key={candidate}
                type="button"
                role="tab"
                aria-selected={selected}
                onClick={() => setView(candidate)}
                style={{
                  font: 'inherit',
                  fontSize: '12px',
                  padding: '4px 10px',
                  borderRadius: '4px',
                  cursor: 'pointer',
                  border: '1px solid var(--mwr-border)',
                  background: selected ? 'var(--mwr-accent)' : 'var(--mwr-surface)',
                  color: selected ? '#ffffff' : 'var(--mwr-text)',
                }}
              >
                {VIEW_LABELS[candidate]}
              </button>
            );
          })}
        </div>
      )}

      {activeView === 'table' ? (
        <TableView content={content} cellRenderer={cellRenderer} />
      ) : (
        <ChartView content={content} view={activeView} />
      )}
    </figure>
  );
};
