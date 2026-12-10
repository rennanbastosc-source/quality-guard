import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { chmodSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { parseLcov, parseUnifiedDiff } from '../templates/js-ts/scripts/check-diff-coverage.mjs';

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
  writeFileSync(path.join(dir, 'src/base.ts'), 'export let count = 0;\n');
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
      ['SF:src/math.ts', 'DA:1,1', 'DA:2,2', 'BRDA:2,0,0,1', 'BRDA:2,0,1,1', 'end_of_record'].join(
        '\n',
      ),
    );
    const res = runChecker(dir, ['coverage/lcov.info', 'main', '--require-dirs=src']);
    assert.equal(res.status, 0, res.stderr);
    assert.match(res.stdout, /Diff coverage OK/);
  } finally {
    cleanup();
  }
});

test('catches uncommitted working-tree edits and untracked files before commit', () => {
  const { dir, cleanup } = makeTempRepo();
  try {
    writeFileSync(path.join(dir, 'src/base.ts'), 'export let count = 0;\nexport const extra = 1;\n');
    writeFileSync(path.join(dir, 'src/fresh.ts'), 'export const fresh = 42;\n');
    writeFileSync(path.join(dir, 'src/blob.bin'), Buffer.from([0, 1, 2, 3]));
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(
      path.join(dir, 'coverage/lcov.info'),
      ['SF:src/base.ts', 'DA:1,1', 'DA:2,0', 'end_of_record'].join('\n'),
    );

    const res = runChecker(dir, ['coverage/lcov.info', 'main', '--require-dirs=src']);
    assert.equal(res.status, 1);
    assert.match(res.stderr, /src\/base\.ts:2/);
    assert.match(res.stderr, /src\/fresh\.ts — arquivo alterado ausente/);
  } finally {
    cleanup();
  }
});

test('ignores user git config that changes diff prefixes, color or external diff', () => {
  const { dir, git, cleanup } = makeTempRepo();
  try {
    for (const [key, value] of [
      ['diff.mnemonicPrefix', 'true'],
      ['diff.noprefix', 'true'],
      ['color.diff', 'always'],
      ['color.ui', 'always'],
      ['diff.external', 'false'],
    ]) {
      git('config', key, value);
    }
    writeFileSync(
      path.join(dir, 'src/base.ts'),
      'export let count = 0;\nexport const committed = 1;\n',
    );
    git('add', '.');
    git('commit', '-m', 'committed change');
    writeFileSync(
      path.join(dir, 'src/base.ts'),
      'export let count = 0;\nexport const committed = 1;\nexport const local = 2;\n',
    );
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(
      path.join(dir, 'coverage/lcov.info'),
      ['SF:src/base.ts', 'DA:1,1', 'DA:2,0', 'DA:3,0', 'end_of_record'].join('\n'),
    );
    const res = runChecker(dir, ['coverage/lcov.info', 'main']);
    assert.equal(res.status, 1, res.stdout);
    assert.match(res.stderr, /src\/base\.ts:2 — linha adicionada sem cobertura/);
    assert.match(res.stderr, /src\/base\.ts:3 — linha adicionada sem cobertura/);
    assert.doesNotMatch(res.stderr, /src\/base\.ts:1 /);
    assert.match(res.stderr, /\(2 pendência\(s\) contra main\)/);
  } finally {
    cleanup();
  }
});

for (const relative of ['false', 'true']) {
  test(`run from a package subdir resolves diff, untracked and lcov paths from the repo root (diff.relative=${relative})`, () => {
    const { dir, git, cleanup } = makeTempRepo();
    try {
      git('config', 'diff.relative', relative);
      const pkg = path.join(dir, 'pkg');
      mkdirSync(path.join(pkg, 'src'), { recursive: true });
      writeFileSync(path.join(pkg, 'src/mod.ts'), 'export const a = 1;\n');
      git('add', '.');
      git('commit', '-m', 'add package');
      writeFileSync(path.join(pkg, 'src/mod.ts'), 'export const a = 1;\nexport const b = 2;\n');
      writeFileSync(path.join(pkg, 'src/fresh.ts'), 'export const fresh = 3;\n');
      // Alteração fora do pacote: não está no lcov nem em --require-dirs, então não conta.
      writeFileSync(path.join(dir, 'src/base.ts'), 'export let count = 0;\nexport const root = 1;\n');
      mkdirSync(path.join(pkg, 'coverage'), { recursive: true });
      writeFileSync(
        path.join(pkg, 'coverage/lcov.info'),
        ['SF:src/mod.ts', 'DA:1,1', 'DA:2,0', 'end_of_record'].join('\n'),
      );
      const res = runChecker(pkg, ['coverage/lcov.info', 'main', '--require-dirs=src']);
      assert.equal(res.status, 1, res.stdout);
      assert.match(res.stderr, /pkg\/src\/mod\.ts:2 — linha adicionada sem cobertura/);
      assert.match(res.stderr, /pkg\/src\/fresh\.ts — arquivo alterado ausente/);
      // Só as linhas de pendência ("  - ..."): no Windows o git avisa de CRLF no stderr citando base.ts.
      assert.doesNotMatch(res.stderr, /^ {2}- .*mod\.ts:1 /m);
      assert.doesNotMatch(res.stderr, /^ {2}- .*base\.ts/m);
      assert.match(res.stderr, /\(2 pendência\(s\) contra main\)/);
    } finally {
      cleanup();
    }
  });
}

test('fails clearly when run outside a git repository', () => {
  const dir = mkdtempSync(path.join(os.tmpdir(), 'qg-nogit-'));
  try {
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(path.join(dir, 'coverage/lcov.info'), 'SF:src/a.ts\nDA:1,1\nend_of_record\n');
    const res = spawnSync(process.execPath, [SCRIPT, 'coverage/lcov.info', 'main'], {
      cwd: dir,
      encoding: 'utf8',
      env: { ...process.env, GIT_CEILING_DIRECTORIES: path.dirname(dir), LC_ALL: 'C', LANGUAGE: 'C' },
    });
    assert.equal(res.status, 1);
    // A causa real do git chega ao usuário, não uma mensagem genérica.
    assert.match(res.stderr, /Não foi possível achar a raiz do repositório git a partir de/);
    assert.match(res.stderr, /not a git repository/);
    assert.doesNotMatch(res.stdout, /Diff coverage OK/);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('says git is missing when git is not on PATH, instead of blaming the repository', () => {
  const { dir, cleanup } = makeTempRepo();
  try {
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(path.join(dir, 'coverage/lcov.info'), 'SF:src/base.ts\nDA:1,1\nend_of_record\n');
    const res = spawnSync(process.execPath, [SCRIPT, 'coverage/lcov.info', 'main'], {
      cwd: dir,
      encoding: 'utf8',
      env: { ...process.env, PATH: path.join(dir, 'sem-git'), Path: path.join(dir, 'sem-git') },
    });
    assert.equal(res.status, 1);
    assert.match(res.stderr, /git não encontrado no PATH/);
    assert.doesNotMatch(res.stderr, /repositório git a partir de/);
  } finally {
    cleanup();
  }
});

// chmod 000 não impede leitura no Windows nem para root: lá o arquivo seria lido e o teste não prova nada.
const canMakeUnreadable = process.platform !== 'win32' && process.getuid?.() !== 0;
test(
  'reads untracked files only when they are in the lcov or under --require-dirs',
  { skip: !canMakeUnreadable && 'chmod 000 não bloqueia leitura aqui' },
  () => {
    const { dir, cleanup } = makeTempRepo();
    const blocked = path.join(dir, 'outro-pacote/dist/bundle.js');
    try {
      mkdirSync(path.dirname(blocked), { recursive: true });
      writeFileSync(blocked, 'gerado\n');
      // Ilegível: se o gate tentar ler o conteúdo, readFileSync lança EACCES e o gate sai 1.
      chmodSync(blocked, 0o000);
      writeFileSync(path.join(dir, 'src/fresh.ts'), 'export const fresh = 1;\n');
      mkdirSync(path.join(dir, 'coverage'), { recursive: true });
      writeFileSync(
        path.join(dir, 'coverage/lcov.info'),
        ['SF:src/fresh.ts', 'DA:1,0', 'end_of_record'].join('\n'),
      );
      const res = runChecker(dir, ['coverage/lcov.info', 'main', '--require-dirs=src']);
      assert.equal(res.status, 1, res.stdout);
      assert.doesNotMatch(res.stderr, /EACCES|bundle\.js/);
      // O untracked relevante continua sendo lido e cobrado.
      assert.match(res.stderr, /src\/fresh\.ts:1 — linha adicionada sem cobertura/);
      assert.match(res.stderr, /\(1 pendência\(s\) contra main\)/);
    } finally {
      chmodSync(blocked, 0o644);
      cleanup();
    }
  },
);

test('handles lines starting with ++ and ++ <space> inside hunks without off-by-one', () => {
  const sampleDiff = [
    'diff --git a/src/inc.ts b/src/inc.ts',
    '--- a/src/inc.ts',
    '+++ b/src/inc.ts',
    '@@ -1,0 +2,4 @@',
    '+++count;',
    '+++ count;',
    '+---comment',
    '+export const after = count;',
  ].join('\n');

  const added = parseUnifiedDiff(sampleDiff);
  assert.deepEqual(added.get('src/inc.ts'), [2, 3, 4, 5]);

  const { dir, cleanup } = makeTempRepo();
  try {
    writeFileSync(
      path.join(dir, 'src/base.ts'),
      'export let count = 0;\n++count;\n++ count;\nexport const after = count;\n',
    );
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(
      path.join(dir, 'coverage/lcov.info'),
      ['SF:src/base.ts', 'DA:1,1', 'DA:2,0', 'DA:3,1', 'DA:4,0', 'end_of_record'].join('\n'),
    );
    const res = runChecker(dir, ['coverage/lcov.info', 'main']);
    assert.equal(res.status, 1);
    assert.match(res.stderr, /src\/base\.ts:2/);
    assert.match(res.stderr, /src\/base\.ts:4/);
    assert.doesNotMatch(res.stderr, /src\/base\.ts:3/);
  } finally {
    cleanup();
  }
});

test('fails on added line with unexercised BRDA branch (0 or -)', () => {
  const { dir, git, cleanup } = makeTempRepo();
  try {
    writeFileSync(
      path.join(dir, 'src/branch.ts'),
      'export const f = (x: boolean) => (x ? 1 : 2);\n',
    );
    git('add', '.');
    git('commit', '-m', 'add branch');
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(
      path.join(dir, 'coverage/lcov.info'),
      ['SF:src/branch.ts', 'DA:1,1', 'BRDA:1,0,0,1', 'BRDA:1,0,1,-', 'end_of_record'].join('\n'),
    );
    const res = runChecker(dir, ['coverage/lcov.info', 'main']);
    assert.equal(res.status, 1);
    assert.match(res.stderr, /src\/branch\.ts:1.*1 branch/);
  } finally {
    cleanup();
  }
});

test('merges duplicate SF records using Math.max for DA and BRDA', () => {
  const { dir, git, cleanup } = makeTempRepo();
  try {
    writeFileSync(
      path.join(dir, 'src/shared.ts'),
      'export const f = (x: boolean) => (x ? 1 : 2);\n',
    );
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

test('rejects malformed LCOV DA and BRDA lines instead of silently treating NaN as covered', () => {
  assert.throws(() => parseLcov('SF:src/a.ts\nDA:1,abc\nend_of_record'), /Linha LCOV DA inválida/);
  assert.throws(() => parseLcov('SF:src/a.ts\nDA:0,1\nend_of_record'), /Linha LCOV DA inválida/);
  assert.throws(() => parseLcov('SF:src/a.ts\nDA:1,-2\nend_of_record'), /Linha LCOV DA inválida/);
  assert.throws(
    () => parseLcov('SF:src/a.ts\nBRDA:1,0\nend_of_record'),
    /Linha LCOV BRDA inválida/,
  );
  assert.throws(
    () => parseLcov('SF:src/a.ts\nBRDA:1,0,0,oops\nend_of_record'),
    /Linha LCOV BRDA inválida/,
  );

  const { dir, cleanup } = makeTempRepo();
  try {
    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(path.join(dir, 'coverage/lcov.info'), 'SF:src/base.ts\nDA:1,NaN\nend_of_record\n');
    const res = runChecker(dir, ['coverage/lcov.info', 'main']);
    assert.equal(res.status, 1);
    assert.match(res.stderr, /Linha LCOV DA inválida/);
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

test('fails clearly when lcov file or baseRef does not exist', () => {
  const { dir, cleanup } = makeTempRepo();
  try {
    const noLcov = runChecker(dir, ['coverage/missing.info', 'main']);
    assert.equal(noLcov.status, 1);
    assert.match(noLcov.stderr, /não encontrado/);

    mkdirSync(path.join(dir, 'coverage'), { recursive: true });
    writeFileSync(path.join(dir, 'coverage/lcov.info'), '');
    const noBase = runChecker(dir, ['coverage/lcov.info', 'origin/nonexistent']);
    assert.equal(noBase.status, 1);
    assert.match(noBase.stderr, /não encontrada/);
  } finally {
    cleanup();
  }
});
