/**
 * Deciding when a cell value is a link.
 *
 * Matched on the VALUE, not the column key. Key names are unreliable in this
 * data: an emitter may canonicalise some, payloads persisted earlier carry
 * whatever the producer wrote, and a model computing rows itself authors keys
 * as prose. A value either parses as an http(s) URL or it does not, which is
 * the same answer for every spelling of `permalink_url`.
 *
 * SECURITY. Cells routinely carry model-derived text, and an anchor's href is
 * exactly where an executable scheme would run. The allowlist is the whole
 * point: only http and https become links; everything else renders as text.
 */

/** The only schemes safe to put in an href. */
const ALLOWED_PROTOCOLS: readonly string[] = ['http:', 'https:'];

/**
 * The value as a linkable URL, or null when it is not one.
 *
 * Returns the ORIGINAL string rather than the parsed href, because `new URL()`
 * normalises (trailing slash, percent-encoding) and a table should show what
 * the data says.
 */
export const httpUrlOf = (value: unknown): string | null => {
  if (typeof value !== 'string') return null;
  const trimmed = value.trim();
  if (!trimmed) return null;

  try {
    const parsed = new URL(trimmed);
    return ALLOWED_PROTOCOLS.includes(parsed.protocol) ? trimmed : null;
  } catch {
    // Not an absolute URL. Deliberately NOT resolved against the page: a
    // relative path in emitted output is not a link to anywhere we can vouch for.
    return null;
  }
};
