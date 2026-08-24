/**
 * A payload sandbox: paste a WidgetSpec, or fetch one from a running service,
 * and see exactly what a host renders.
 *
 * This exists because the gallery only shows payloads that are checked in. A
 * backend team needs to point at THEIR endpoint and see THEIR data before they
 * have any frontend of their own -- which is the whole adoption question.
 *
 * It is also the smallest possible example of hosting the package: import the
 * component, import tokens.css, pass a payload. There is nothing else to it.
 */
import { StrictMode, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { DataVizRenderer } from '../../src/DataVizRenderer';
import type { DataVizV1 } from '../../src/types';
import '../../src/tokens.css';

import sample from '../../../widget-schemas/tests/fixtures/backend_bid_multiplier.json';

const panel = {
  border: '1px solid var(--mwr-border)',
  borderRadius: '8px',
  padding: '16px',
  background: 'var(--mwr-surface)',
} as const;

const App = () => {
  const [text, setText] = useState(JSON.stringify(sample, null, 2));
  const [url, setUrl] = useState('');
  const [error, setError] = useState<string | null>(null);

  let payload: DataVizV1 | null = null;
  let parseError: string | null = null;
  try {
    payload = JSON.parse(text) as DataVizV1;
  } catch (e) {
    parseError = e instanceof Error ? e.message : String(e);
  }

  const fetchPayload = async () => {
    setError(null);
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      setText(JSON.stringify(await response.json(), null, 2));
    } catch (e) {
      // Most often CORS when pointing at a service on another origin -- worth
      // saying plainly rather than leaving an empty panel.
      setError(e instanceof Error ? e.message : String(e));
    }
  };

  return (
    <main
      style={{
        fontFamily: 'system-ui, sans-serif',
        color: 'var(--mwr-text)',
        background: 'var(--mwr-surface)',
        minHeight: '100vh',
        padding: '24px',
        display: 'grid',
        gridTemplateColumns: 'minmax(320px, 1fr) minmax(320px, 1.2fr)',
        gap: '24px',
        alignItems: 'start',
      }}
    >
      <section style={panel}>
        <h1 style={{ fontSize: '16px', marginTop: 0 }}>Payload</h1>

        <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
          <input
            value={url}
            onChange={e => setUrl(e.target.value)}
            placeholder="http://localhost:8000/segments/widget"
            style={{
              flex: 1,
              font: 'inherit',
              fontSize: '13px',
              padding: '6px 8px',
              borderRadius: '4px',
              border: '1px solid var(--mwr-border)',
              background: 'var(--mwr-surface)',
              color: 'var(--mwr-text)',
            }}
          />
          <button
            type="button"
            onClick={fetchPayload}
            disabled={!url}
            style={{
              font: 'inherit',
              fontSize: '13px',
              padding: '6px 12px',
              borderRadius: '4px',
              cursor: url ? 'pointer' : 'not-allowed',
              border: '1px solid var(--mwr-border)',
              background: 'var(--mwr-accent)',
              color: '#fff',
            }}
          >
            Fetch
          </button>
        </div>

        {error && (
          <p style={{ color: '#dc2626', fontSize: '12px', marginTop: 0 }}>
            {error} — if this is CORS, the service must allow this origin.
          </p>
        )}

        <textarea
          value={text}
          onChange={e => setText(e.target.value)}
          spellCheck={false}
          style={{
            width: '100%',
            height: '60vh',
            font: '12px/1.5 ui-monospace, monospace',
            padding: '10px',
            borderRadius: '4px',
            border: `1px solid ${parseError ? '#dc2626' : 'var(--mwr-border)'}`,
            background: 'var(--mwr-surface-muted)',
            color: 'var(--mwr-text)',
            resize: 'vertical',
          }}
        />
        {parseError && (
          <p style={{ color: '#dc2626', fontSize: '12px' }}>Invalid JSON: {parseError}</p>
        )}
      </section>

      <section style={panel}>
        <h1 style={{ fontSize: '16px', marginTop: 0 }}>Rendered</h1>
        {payload ? (
          <DataVizRenderer content={payload} />
        ) : (
          <p style={{ color: 'var(--mwr-text-muted)', fontSize: '13px' }}>
            Fix the JSON on the left to see it render.
          </p>
        )}
      </section>
    </main>
  );
};

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
