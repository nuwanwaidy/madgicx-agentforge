import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import type { DataVizV1 } from '../src/types';

/**
 * The fixture corpus, shared with the schema tests and the Storybook gallery.
 *
 * Deliberately the SAME files the Python side validates, rather than a copy:
 * a payload that is valid in one language and unrenderable in the other is
 * precisely the drift this package exists to prevent, and duplicated fixtures
 * would hide it.
 */
const FIXTURE_DIR = join(__dirname, '..', '..', 'widget-schemas', 'tests', 'fixtures');

export const fixtureNames = (): string[] =>
  readdirSync(FIXTURE_DIR)
    .filter(name => name.endsWith('.json'))
    .sort();

export const loadFixture = (name: string): DataVizV1 =>
  JSON.parse(readFileSync(join(FIXTURE_DIR, name), 'utf8')) as DataVizV1;
