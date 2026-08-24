import type { StorybookConfig } from '@storybook/react-vite';

/**
 * The visual gallery for the renderer.
 *
 * Stories are generated from the shared fixture corpus rather than written by
 * hand, so a fixture added for the schema tests shows up here automatically and
 * there is no second list to keep in sync.
 */
const config: StorybookConfig = {
  stories: ['../src/**/*.stories.tsx'],
  addons: ['@storybook/addon-essentials'],
  framework: { name: '@storybook/react-vite', options: {} },
  // Internal tooling in a private repo -- no usage data leaves the machine.
  core: { disableTelemetry: true },
};

export default config;
