import { useState } from 'react';

/**
 * Shown when a payload declares a version this package does not know.
 *
 * Degrading rather than crashing is the whole forward-compatibility policy: an
 * emitter and a renderer are separately deployed packages, so a producer WILL
 * at some point be newer than the page rendering its output. The raw payload
 * stays reachable so the data is not lost, only its presentation.
 */
export const UnsupportedVersion = ({
  version,
  knownMaxVersion,
  payload,
}: {
  readonly version: number;
  readonly knownMaxVersion: number;
  readonly payload: unknown;
}) => {
  const [showRaw, setShowRaw] = useState(false);

  return (
    <div
      style={{
        border: '1px solid var(--mwr-border)',
        borderRadius: '6px',
        padding: '12px',
        background: 'var(--mwr-surface-muted)',
        color: 'var(--mwr-text)',
        fontSize: '13px',
      }}
    >
      <p style={{ margin: 0 }}>
        This content needs a newer version of the viewer (needs v{version}, this build
        understands up to v{knownMaxVersion}).
      </p>
      <button
        type="button"
        onClick={() => setShowRaw(value => !value)}
        style={{
          marginTop: '8px',
          background: 'none',
          border: 'none',
          padding: 0,
          color: 'var(--mwr-accent)',
          textDecoration: 'underline',
          cursor: 'pointer',
          font: 'inherit',
        }}
      >
        {showRaw ? 'Hide raw data' : 'Show raw data'}
      </button>
      {showRaw && (
        <pre
          style={{
            marginTop: '8px',
            maxHeight: '240px',
            overflow: 'auto',
            fontSize: '12px',
            color: 'var(--mwr-text-muted)',
          }}
        >
          {JSON.stringify(payload, null, 2)}
        </pre>
      )}
    </div>
  );
};
