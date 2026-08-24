import type { ColumnType } from './types';

/** Rendered when a value is absent. */
const EM_DASH = '—';

/**
 * A cell value as display text.
 *
 * Formatting is driven by the column's declared `type`, not by inspecting the
 * value: two columns holding the number 5 render differently if one is declared
 * a count and the other a date, and only the payload knows which.
 */
export const formatCell = (value: unknown, type: ColumnType): string => {
  if (value === null || value === undefined) return EM_DASH;
  if (type === 'number' && typeof value === 'number') return value.toLocaleString();
  return String(value);
};
