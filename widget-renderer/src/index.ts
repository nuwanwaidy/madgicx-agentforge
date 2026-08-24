/**
 * @madgicx/widget-renderer — public surface.
 *
 * Renders a widget payload and nothing else: no chat, no network, no UIKit.
 * React, react-dom and recharts are peers, supplied by the host.
 *
 * Import the stylesheet once, anywhere in the host:
 *   import '@madgicx/widget-renderer/tokens.css';
 * It only defines fallback custom properties; a host overrides any of them by
 * declaring the same property at a higher scope.
 */
export { DataVizRenderer, KNOWN_MAX_VERSION } from './DataVizRenderer';
export { TableView, type CellRenderer } from './TableView';
export { ChartView } from './ChartView';
export { UnsupportedVersion } from './UnsupportedVersion';
export { httpUrlOf } from './httpUrl';
export { formatCell } from './formatCell';
export type { AxisMapping, Column, ColumnType, DataVizV1, Row, ViewType } from './types';
