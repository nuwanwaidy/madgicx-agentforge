/**
 * Public types, re-exported from the generated bindings.
 *
 * The definitions in ./generated are derived from the canonical JSON Schema in
 * widget-schemas/ by its codegen -- never hand-written. They are committed, and
 * CI fails on any diff between them and the schema.
 *
 * This module exists so consumers import from the package root rather than a
 * build-artifact path, and so the rename of a generated symbol is a one-line
 * change here rather than a change at every call site.
 */
export type {
  AxisMapping,
  Column,
  ColumnType,
  DataVizV1,
  Row,
  ViewType,
} from './generated/data_viz_v1';
