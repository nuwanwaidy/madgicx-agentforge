import type { ReactNode } from 'react';
import type { Column, DataVizV1, Row } from './types';
import { formatCell } from './formatCell';
import { httpUrlOf } from './httpUrl';

/**
 * Lets a host render particular cells itself.
 *
 * This is the seam that keeps product-specific behaviour out of a generic
 * package. Chat, for instance, turns an ad-id cell into a hover preview that
 * needs its own API client and account context -- none of which belongs here.
 * A host returns `undefined` to fall through to the default rendering, so it
 * only has to handle the cells it actually cares about.
 */
export type CellRenderer = (args: {
  readonly column: Column;
  readonly row: Row;
  readonly value: unknown;
  /** What the default renderer would have shown; useful as a link label. */
  readonly text: string;
}) => ReactNode | undefined;

type TableViewProps = {
  readonly content: DataVizV1;
  readonly cellRenderer?: CellRenderer;
};

const cellStyle = (column: Column) =>
  ({
    textAlign: column.type === 'number' ? 'right' : 'left',
    padding: '6px 10px',
    borderBottom: '1px solid var(--mwr-border-subtle)',
    whiteSpace: 'nowrap',
  }) as const;

/**
 * A cell that links out when its value is an http(s) URL, and is plain text
 * otherwise.
 *
 * `noopener noreferrer` because the target is emitted data and must not reach
 * `window.opener`. Truncated with a tooltip rather than wrapped: a permalink is
 * long enough to push every other column off-screen, and the cells set `nowrap`.
 */
const UrlOrText = ({ value, text }: { readonly value: unknown; readonly text: string }) => {
  const url = httpUrlOf(value);
  if (!url) return <>{text}</>;

  return (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      title={url}
      style={{
        color: 'var(--mwr-accent)',
        textDecoration: 'underline',
        display: 'inline-block',
        maxWidth: '260px',
        overflow: 'hidden',
        textOverflow: 'ellipsis',
        verticalAlign: 'bottom',
      }}
    >
      {text}
    </a>
  );
};

/**
 * Renders the dataset as an HTML table using the column metadata.
 *
 * The table is the faithful rendering of what the emitter returned: every row,
 * every column, in the declared order. Charts rearrange and hide data, which is
 * why the table is always applicable and the charts are opt-in.
 */
export const TableView = ({ content, cellRenderer }: TableViewProps) => (
  // The table scrolls inside its own box rather than making the page scroll
  // sideways -- a wide breakdown otherwise overflows whatever it is embedded in.
  <div style={{ overflowX: 'auto' }}>
    <table
      style={{
        borderCollapse: 'collapse',
        width: '100%',
        fontSize: '13px',
        color: 'var(--mwr-text)',
      }}
    >
      <thead>
        <tr>
          {content.columns.map(column => (
            <th
              key={column.key}
              scope="col"
              style={{
                textAlign: column.type === 'number' ? 'right' : 'left',
                padding: '6px 10px',
                borderBottom: '1px solid var(--mwr-border)',
                whiteSpace: 'nowrap',
              }}
            >
              {column.label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {content.dataset.map((row, rowIndex) => (
          <tr key={rowIndex}>
            {content.columns.map(column => {
              const value = row[column.key];
              const text = formatCell(value, column.type);
              const custom = cellRenderer?.({ column, row, value, text });

              return (
                <td key={column.key} style={cellStyle(column)}>
                  {custom !== undefined ? custom : <UrlOrText value={value} text={text} />}
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);
