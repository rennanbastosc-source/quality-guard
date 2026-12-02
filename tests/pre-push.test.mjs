import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const HOOK = path.resolve('templates/hooks/pre-push');

function findSh() {
  if (process.platform !== 'win32') return 'sh';
  const candidates = [
    'C:/Program Files/Git/bin/sh.exe',
    'C:/Program Files/Git/usr/bin/sh.exe',
    'C:/Program Files (x86)/Git/bin/sh.exe',
  ];
  return candidates.find((p) => existsSync(p)) || 'sh';
}

function runHook(stdin) {
  return spawnSync(findSh(), [HOOK], {
    input: stdin,
    encoding: 'utf8',
  });
}

const SHA = '1111111111111111111111111111111111111111';
const ZERO = '0000000000000000000000000000000000000000';

test('blocks direct push to main and master', () => {
  for (const branch of ['main', 'master']) {
    const res = runHook(`refs/heads/${branch} ${SHA} refs/heads/${branch} ${SHA}\n`);
    assert.equal(res.status, 1);
    assert.match(res.stderr, new RegExp(`Push direto em ${branch} bloqueado`));
  }
});

test('allows push to feature branch and tags', () => {
  const res = runHook(
    `refs/heads/feat/abc ${SHA} refs/heads/feat/abc ${ZERO}\nrefs/tags/v1.0.0 ${SHA} refs/tags/v1.0.0 ${ZERO}\n`,
  );
  assert.equal(res.status, 0, res.stderr);
});

test('allows ref deletion and still blocks mixed push targeting master', () => {
  const delOnly = runHook(`(delete) ${ZERO} refs/heads/feat/old ${SHA}\n`);
  assert.equal(delOnly.status, 0, delOnly.stderr);

  const mixed = runHook(
    `(delete) ${ZERO} refs/heads/feat/old ${SHA}\nrefs/heads/master ${SHA} refs/heads/master ${SHA}\n`,
  );
  assert.equal(mixed.status, 1);
  assert.match(mixed.stderr, /Push direto em master bloqueado/);
});
