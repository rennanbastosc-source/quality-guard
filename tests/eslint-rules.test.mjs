import assert from 'node:assert/strict';
import test from 'node:test';
import { DEFAULT_DB_MOCK_RX, qualityRules } from '../templates/js-ts/eslint.quality-rules.mjs';

test('qualityRules builds base complexity, legacy ratchet and AST DB-mock rules', () => {
  const blocks = qualityRules({
    sourceFiles: ['src/**/*.ts'],
    testFiles: ['tests/**/*.ts'],
    maxComplexity: 15,
    legacyMaxByFile: { 'src/legacy.ts': 24 },
  });

  assert.equal(blocks.length, 3);
  assert.deepEqual(blocks[0], {
    files: ['src/**/*.ts'],
    rules: { complexity: ['error', { max: 15 }] },
  });
  assert.deepEqual(blocks[1], {
    files: ['src/legacy.ts'],
    rules: { complexity: ['error', { max: 24 }] },
  });
  assert.equal(blocks[2].rules['no-restricted-syntax'][0], 'error');
  assert.equal(blocks[2].rules['no-restricted-syntax'].length, 3);
});

test('DEFAULT_DB_MOCK_RX matches db/prisma/database/drizzle with or without index and extension', () => {
  for (const hit of [
    '@backend/lib/db',
    '../lib/db.js',
    '../lib/db.ts',
    '../lib/drizzle/index.ts',
    'prisma',
    './database.mjs',
  ]) {
    assert.match(hit, DEFAULT_DB_MOCK_RX);
  }
  for (const miss of ['@backend/lib/env', 'nodemailer', './dbHelper.ts']) {
    assert.doesNotMatch(miss, DEFAULT_DB_MOCK_RX);
  }
});
