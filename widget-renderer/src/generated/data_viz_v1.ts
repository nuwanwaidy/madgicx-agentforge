/**
 * Data-type hint driving cell formatting and axis choice.
 *
 * This interface was referenced by `DataVizV1`'s JSON-Schema
 * via the `definition` "ColumnType".
 */
export type ColumnType = "string" | "number" | "date";
/**
 * A renderable view of a dataset.
 *
 * This interface was referenced by `DataVizV1`'s JSON-Schema
 * via the `definition` "ViewType".
 */
export type ViewType = "table" | "line" | "bar" | "pie";

/**
 * A self-contained dataset viewer. Carries its rows inline alongside everything a renderer needs to draw them, so switching between table and chart views is client-side with no round trip. A renderer draws what this says and computes nothing.
 */
export interface DataVizV1 {
  /**
   * Heading shown above the table or chart.
   */
  title: string;
  /**
   * The rows. Each object's keys correspond to columns[].key. Embedded inline rather than referenced so a view switch needs no round trip; the emitter is responsible for keeping this within a sane size.
   */
  dataset: Row[];
  /**
   * Column metadata, in display order.
   *
   * @minItems 1
   */
  columns: [Column, ...Column[]];
  /**
   * Every view that can honestly represent this data, computed by the emitter. A renderer offers exactly these and MUST NOT recompute the set: the rules encode judgements that cannot be re-derived from shape alone, and an earlier revision which let each side decide for itself shipped charts putting dollars, a ratio and a count on one axis. A single entry means no view switcher is shown.
   *
   * @minItems 1
   */
  applicable_views: [ViewType, ...ViewType[]];
  /**
   * The view to render first. Must be a member of applicable_views.
   */
  recommended_view: ViewType;
  mapping: AxisMapping;
}
/**
 * One dataset row, keyed by column key. Values are whatever the source produced; the renderer formats them using the column's type.
 *
 * This interface was referenced by `DataVizV1`'s JSON-Schema
 * via the `definition` "Row".
 */
export interface Row {
  [k: string]: unknown;
}
/**
 * This interface was referenced by `DataVizV1`'s JSON-Schema
 * via the `definition` "Column".
 */
export interface Column {
  /**
   * The key used for this column in each dataset row.
   */
  key: string;
  /**
   * Human-readable column header.
   */
  label: string;
  type: ColumnType;
}
/**
 * Which columns carry the axes. Stated rather than inferred, so every renderer in any language draws the same chart from the same payload -- a renderer that re-derives axes from column types is reimplementing a rule it can silently disagree about.
 *
 * This interface was referenced by `DataVizV1`'s JSON-Schema
 * via the `definition` "AxisMapping".
 */
export interface AxisMapping {
  /**
   * Column key for the x-axis (line/bar) or the slice names (pie). Null when only the table view applies and no chart axis is meaningful.
   */
  category_key: string | null;
  /**
   * Column keys plotted as series. Empty when only the table view applies.
   */
  series_keys: string[];
}
