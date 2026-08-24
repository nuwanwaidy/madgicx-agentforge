import type { Preview } from '@storybook/react';

// Only the package's own tokens.css is loaded -- deliberately NO design-system
// theme. This is the host configuration that fails silently: the chat renderers
// this package descends from used custom properties defined in a SCSS theme that
// a host could easily not load, producing invisible controls and no error. If
// the gallery looks right here, the fallbacks are doing their job.
import '../src/tokens.css';

const preview: Preview = {
  parameters: {
    layout: 'padded',
    controls: { expanded: true },
  },
};

export default preview;
