import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';

const SCRIPT = path.resolve('templates/js-ts/scripts/check-diff-coverage.mjs');

function makeTempRepo() {
  const dir = mkdtempSync(path.join(os.tmpdir(), 'qg-diffcov-'));
  const git = (...args) =>
    execFileSync('git', args, {
      cwd: dir,
      encoding: 'utf8',
      env: {
        ...process.env,
        GIT_AUTHOR_NAME: 'Test',
        GIT_AUTHOR_EMAIL: 'test@example.com',
        GIT_COMMITTER_NAME: 'Test',
        GIT_COMMITTER_EMAIL: 'test@example.com',
      },
    });
  git('init', '-b', 'main');
  mkdirSync(path.join(dir, 'src'), { recursive: true });
  writeFileSync(path.join(dir, 'src/base.ts'), 'export const a = 1;\n');
  git('add', '.');
  git('commit', '-m', 'init');
  git('checkout', '-b', 'feat/test');
  return { dir, git, cleanup: () => rmSync(dir, { recursive: true, force: true }) };
}

function runChecker(cwd, args) {
  return spawnSync(process.execPath, [SCRIPT, ...args], {
    cwd,
    encoding: 'utf8',
  });
}

test('passes when all added lines and branches are covered', () => {
  const { dir, git, cleanup } = makeTempRepo();
  try {
    writeFileSync(
      path.join(dir, 'src/math.ts'),
      'export function abs(n: number) {\n  return n < 0 ? -n : n;\n}\n',
    );
    git('add', '.');
    git('commit', '-m', 'add math');
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(
      path.join(dir, 'coverage/lcov.info'),
      [
        'SF:src/math.ts',
        'DA:1,1',
        'DA:2,2',
        'BRDA:2,0,0,1',
        'BRDA:2,0,1,1',
        'end_of_record',
      ].join('\n'),
    );
    const res = runChecker(dir, ['coverage/lcov.info', 'main', '--require-dirs=src']);
    assert.equal(res.status, 0, res.stderr);
  } finally {
    cleanup();
  }
});

test('fails on added line with 0 hits', () => {
  const { dir, git, cleanup } = makeTempRepo();
  try {
    writeFileSync(path.join(dir, 'src/math.ts'), 'export const x = 1;\nexport const y = 2;\n');
    git('add', '.');
    git('commit', '-m', 'add math');
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(
      path.join(dir, 'coverage/lcov.info'),
      ['SF:src/math.ts', 'DA:1,1', 'DA:2,0', 'end_of_record'].join('\n'),
    );
    const res = runChecker(dir, ['coverage/lcov.info', 'main']);
    assert.equal(res.status, 1);
    assert.match(res.stderr, /src\/math\.ts:2/);
  } finally {
    cleanup();
  }
});

test('fails on added line with unexercised BRDA branch', () => {
  const { dir, git, cleanup } = makeTempRepo();
  try {
    writeFileSync(path.join(dir, 'src/branch.ts'), 'export const f = (x: boolean) => (x ? 1 : 2);\n');
    git('add', '.');
    git('commit', '-m', 'add branch');
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(
      path.join(dir, 'coverage/lcov.info'),
      ['SF:src/branch.ts', 'DA:1,1', 'BRDA:1,0,0,1', 'BRDA:1,0,1,0', 'end_of_record'].join('\n'),
    );
    const res = runChecker(dir, ['coverage/lcov.info', 'main']);
    assert.equal(res.status, 1);
    assert.match(res.stderr, /src\/branch\.ts:1.*branch/);
  } finally {
    cleanup();
  }
});

test('merges duplicate SF records using Math.max for DA and BRDA', () => {
  const { dir, git, cleanup } = makeTempRepo();
  try {
    writeFileSync(path.join(dir, 'src/shared.ts'), 'export const f = (x: boolean) => (x ? 1 : 2);\n');
    git('add', '.');
    git('commit', '-m', 'add shared');
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(
      path.join(dir, 'coverage/lcov.info'),
      [
        'SF:src/shared.ts',
        'DA:1,2',
        'BRDA:1,0,0,1',
        'BRDA:1,0,1,0',
        'end_of_record',
        'SF:src/shared.ts',
        'DA:1,0',
        'BRDA:1,0,0,0',
        'BRDA:1,0,1,1',
        'end_of_record',
      ].join('\n'),
    );
    const res = runChecker(dir, ['coverage/lcov.info', 'main']);
    assert.equal(res.status, 0, res.stderr);
  } finally {
    cleanup();
  }
});

test('handles UTF-8 paths with accents via core.quotepath=false', () => {
  const { dir, git, cleanup } = makeTempRepo();
  try {
    writeFileSync(path.join(dir, 'src/ação.ts'), 'export const ok = true;\n');
    git('add', '.');
    git('commit', '-m', 'add utf8 file');
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(
      path.join(dir, 'coverage/lcov.info'),
      ['SF:src/ação.ts', 'DA:1,0', 'end_of_record'].join('\n'),
    );
    const res = runChecker(dir, ['coverage/lcov.info', 'main']);
    assert.equal(res.status, 1);
    assert.match(res.stderr, /src\/ação\.ts:1/);
  } finally {
    cleanup();
  }
});

test('fails when required dir file is missing from lcov, unless excluded', () => {
  const { dir, git, cleanup } = makeTempRepo();
  try {
    writeFileSync(path.join(dir, 'src/untested.ts'), 'export const nope = 1;\n');
    git('add', '.');
    git('commit', '-m', 'add untested');
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(path.join(dir, 'coverage/lcov.info'), 'SF:src/base.ts\nDA:1,1\nend_of_record\n');

    const failed = runChecker(dir, ['coverage/lcov.info', 'main', '--require-dirs=src']);
    assert.equal(failed.status, 1);
    assert.match(failed.stderr, /src\/untested\.ts.*ausente/);

    const excluded = runChecker(dir, [
      'coverage/lcov.info',
      'main',
      '--require-dirs=src',
      '--exclude=src/untested.ts',
    ]);
    assert.equal(excluded.status, 0, excluded.stderr);
  } finally {
    cleanup();
  }
});

test('fails clearly when baseRef does not exist', () => {
  const { dir, cleanup } = makeTempRepo();
  try {
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(path.join(dir, 'coverage/lcov.info'), '');
    const res = runChecker(dir, ['coverage/lcov.info', 'origin/nonexistent']);
    assert.equal(res.status, 1);
    assert.match(res.stderr, /não encontrada/);
  } finally {
    cleanup();
  }
});
