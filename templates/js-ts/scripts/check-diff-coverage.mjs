#!/usr/bin/env node
/**
 * Quality Guard — Diff Coverage Gate (100% das linhas e branches alteradas).
 *
 * Lê `coverage/lcov.info` (Vitest/Jest/c8/Istanbul) e compara contra
 * `git diff -U0 -M <merge-base>` (commits da branch + working tree local) e
 * arquivos novos untracked.
 *
 * Uso:
 *   node scripts/check-diff-coverage.mjs [lcovPath] [baseRef] \
 *     [--require-dirs=src/,lib/] [--exclude=src/types.ts,src/index.ts]
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, realpathSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export function flagList(rawArgs, prefix) {
  const found = rawArgs.find((a) => a.startsWith(prefix));
  if (!found) return [];
  return found
    .slice(prefix.length)
    .split(',')
    .map((s) => s.trim().replaceAll('\\', '/').replace(/^\.\//, ''))
    .filter(Boolean);
}

// Caminho relativo à raiz do repo (rootDir). Caminho relativo é resolvido a partir de baseDir,
// a pasta de onde o gate roda: o LCOV e os flags de um pacote (ex.: backend/) são relativos a ela.
export function normalizePath(filePath, rootDir = process.cwd(), baseDir = rootDir) {
  const rel = path.relative(rootDir, path.resolve(baseDir, filePath));
  return rel.replaceAll('\\', '/');
}

function parseDaLine(raw, curLines) {
  const [ln, hits] = raw.slice(3).split(',');
  const n = Number(ln);
  const h = Number(hits);
  if (!Number.isInteger(n) || n <= 0 || !Number.isFinite(h) || h < 0) {
    throw new Error(`Linha LCOV DA inválida: "${raw}"`);
  }
  curLines.set(n, Math.max(curLines.get(n) ?? 0, h));
}

function parseBrdaLine(raw, curBranches) {
  const parts = raw.slice(5).split(',');
  if (parts.length < 4) {
    throw new Error(`Linha LCOV BRDA inválida: "${raw}"`);
  }
  const [ln, blk, br, taken] = parts;
  const n = Number(ln);
  const hits = taken === '-' ? 0 : Number(taken);
  if (!Number.isInteger(n) || n <= 0 || !blk || !br || !Number.isFinite(hits) || hits < 0) {
    throw new Error(`Linha LCOV BRDA inválida: "${raw}"`);
  }
  const key = `${n}:${blk}:${br}`;
  curBranches.set(key, Math.max(curBranches.get(key) ?? 0, hits));
}

export function parseLcov(text, rootDir = process.cwd(), baseDir = rootDir) {
  const lines = new Map(); // file -> Map<lineNo, maxHits>
  const branches = new Map(); // file -> Map<"line:block:branch", maxTaken>
  let cur = null;
  for (const raw of text.split(/\r?\n/)) {
    if (raw.startsWith('SF:')) {
      cur = normalizePath(raw.slice(3).trim(), rootDir, baseDir);
      if (!lines.has(cur)) lines.set(cur, new Map());
      if (!branches.has(cur)) branches.set(cur, new Map());
    } else if (raw.startsWith('DA:') && cur) {
      parseDaLine(raw, lines.get(cur));
    } else if (raw.startsWith('BRDA:') && cur) {
      parseBrdaLine(raw, branches.get(cur));
    } else if (raw === 'end_of_record') {
      cur = null;
    }
  }
  return { lines, branches };
}

function parseHunkHeader(row) {
  const match = /^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/.exec(row);
  if (!match) return null;
  return {
    remOld: match[2] === undefined ? 1 : Number(match[2]),
    newLine: Number(match[3]),
    remNew: match[4] === undefined ? 1 : Number(match[4]),
  };
}

function consumeHunkRow(row, state, added) {
  if (row.startsWith('\\')) return;
  if (row.startsWith('+') && state.remNew > 0) {
    if (!added.has(state.file)) added.set(state.file, []);
    added.get(state.file).push(state.newLine++);
    state.remNew--;
  } else if (row.startsWith('-') && state.remOld > 0) {
    state.remOld--;
  } else if (row.startsWith(' ') && state.remOld > 0 && state.remNew > 0) {
    state.newLine++;
    state.remOld--;
    state.remNew--;
  }
}

export function parseUnifiedDiff(diffText) {
  const added = new Map();
  const state = { file: null, newLine: 0, remOld: 0, remNew: 0 };

  for (const row of diffText.split(/\r?\n/)) {
    if (state.remOld > 0 || state.remNew > 0) {
      consumeHunkRow(row, state, added);
      continue;
    }
    if (row.startsWith('diff --git ')) {
      state.file = null;
    } else if (row.startsWith('+++ b/')) {
      state.file = row.slice(6).replace(/\t$/, '');
    } else if (row.startsWith('+++ ')) {
      state.file = null;
    } else if (row.startsWith('@@ ') && state.file) {
      const hunk = parseHunkHeader(row);
      if (hunk) Object.assign(state, hunk);
    }
  }
  return added;
}

// realpath nas duas pontas: o git devolve o caminho real, e o cwd pode vir por symlink
// (/var → /private/var no macOS) ou com nome curto 8.3 no Windows (RUNNER~1).
export function realDir(dir) {
  return realpathSync.native(path.resolve(dir));
}

// A mensagem preserva a causa real: git ausente do PATH, "not a git repository",
// "dubious ownership", GIT_DIR inválido... cada uma pede uma correção diferente.
export function repoRoot(cwd = process.cwd()) {
  let top;
  try {
    top = execFileSync('git', ['rev-parse', '--show-toplevel'], {
      cwd,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
    }).trim();
  } catch (err) {
    if (err.code === 'ENOENT') {
      throw new Error('git não encontrado no PATH: instale o git ou ajuste o PATH.');
    }
    const detail = String(err.stderr ?? '').trim() || err.message;
    throw new Error(`Não foi possível achar a raiz do repositório git a partir de "${cwd}": ${detail}`);
  }
  return realDir(top);
}

function resolveMergeBase(baseRef, cwd) {
  try {
    execFileSync('git', ['rev-parse', '--verify', '--quiet', baseRef], { cwd, stdio: 'ignore' });
  } catch {
    throw new Error(`Base "${baseRef}" não encontrada. Use checkout com fetch-depth: 0.`);
  }
  try {
    return execFileSync('git', ['merge-base', baseRef, 'HEAD'], { cwd, encoding: 'utf8' }).trim();
  } catch {
    throw new Error(`Não foi possível resolver merge-base entre "${baseRef}" e HEAD.`);
  }
}

// isRelevant filtra pelo caminho antes de ler o conteúdo: da raiz do repo, ls-files lista os
// untracked de todos os pacotes, e só interessam os que estão no LCOV ou em --require-dirs.
function addUntrackedFiles(added, cwd, isRelevant) {
  const out = execFileSync(
    'git',
    ['-c', 'core.quotepath=false', 'ls-files', '--others', '--exclude-standard', '--full-name'],
    { cwd, encoding: 'utf8', maxBuffer: 20 * 1024 * 1024 },
  );
  for (const rel of out.split(/\r?\n/).filter(Boolean)) {
    const abs = path.join(cwd, rel);
    if (!isRelevant(rel) || !existsSync(abs) || added.has(rel)) continue;
    const content = readFileSync(abs, 'utf8');
    if (content.includes('\0')) continue;
    const count = content.length === 0 ? 0 : content.split(/\r?\n/).length;
    if (count > 0) {
      added.set(rel, Array.from({ length: count }, (_, idx) => idx + 1));
    }
  }
}

// Linhas adicionadas, com caminhos relativos à raiz do repo (root), de onde quer que o gate rode.
export function collectAddedLines(
  baseRef,
  cwd = process.cwd(),
  root = repoRoot(cwd),
  isRelevant = () => true,
) {
  const mergeBase = resolveMergeBase(baseRef, cwd);
  // Formato fixo, imune à config do usuário: diff.mnemonicPrefix (c/ w/), diff.noprefix,
  // color.diff=always, diff.external e textconv mudariam as linhas "+++ b/" que o parser lê
  // e o gate passaria vazio (nenhuma linha adicionada encontrada). --no-relative e rodar na raiz:
  // diff.relative cortaria o diff na subpasta e mudaria a base dos caminhos.
  const diffText = execFileSync(
    'git',
    [
      '-c',
      'core.quotepath=false',
      'diff',
      '--no-color',
      '--no-ext-diff',
      '--no-textconv',
      '--src-prefix=a/',
      '--dst-prefix=b/',
      '--no-relative',
      '-U0',
      '-M',
      mergeBase,
    ],
    { cwd: root, encoding: 'utf8', maxBuffer: 20 * 1024 * 1024 },
  );
  const added = parseUnifiedDiff(diffText);
  addUntrackedFiles(added, root, isRelevant);
  return added;
}

function isRequiredMissingFile(file, requireDirs) {
  return (
    requireDirs.some((dir) => file.startsWith(dir)) &&
    /\.[cm]?[jt]sx?$/.test(file) &&
    !/(\.d\.ts|\.(test|spec)\.[cm]?[jt]sx?)$/.test(file)
  );
}

function countUnexercisedBranchesByLine(branchMap) {
  const byLine = new Map();
  for (const [key, hits] of (branchMap ?? new Map()).entries()) {
    if (hits === 0) {
      const ln = Number(key.split(':')[0]);
      byLine.set(ln, (byLine.get(ln) ?? 0) + 1);
    }
  }
  return byLine;
}

export function evaluateDiffCoverage({
  lcov,
  added,
  lcovPath = 'coverage/lcov.info',
  requireDirs = [],
  excludedFiles = new Set(),
}) {
  const failures = [];
  for (const [file, nums] of added.entries()) {
    if (excludedFiles.has(file)) continue;
    const fileLines = lcov.lines.get(file);
    if (!fileLines) {
      if (isRequiredMissingFile(file, requireDirs)) {
        failures.push(`${file} — arquivo alterado ausente do ${lcovPath}`);
      }
      continue;
    }
    const unexercisedByLine = countUnexercisedBranchesByLine(lcov.branches.get(file));
    for (const n of nums) {
      if (fileLines.get(n) === 0) {
        failures.push(`${file}:${n} — linha adicionada sem cobertura (0 hits)`);
      } else if (unexercisedByLine.get(n)) {
        failures.push(`${file}:${n} — ${unexercisedByLine.get(n)} branch(es) não exercitada(s)`);
      }
    }
  }
  return failures;
}

export function main(rawArgs = process.argv.slice(2), cwd = process.cwd()) {
  const positional = rawArgs.filter((a) => !a.startsWith('--'));
  const lcovPath = positional[0] || 'coverage/lcov.info';
  const baseRef =
    positional[1] ||
    (process.env.GITHUB_BASE_REF ? `origin/${process.env.GITHUB_BASE_REF}` : 'origin/main');
  let root;
  try {
    root = repoRoot(cwd);
    cwd = realDir(cwd);
  } catch (err) {
    console.error(err.message);
    process.exit(1);
  }
  // Flags são relativos à pasta de onde o gate roda; a comparação é feita na raiz do repo.
  const requireDirs = flagList(rawArgs, '--require-dirs=').map(
    (s) => `${normalizePath(s, root, cwd)}/`,
  );
  const excludedFiles = new Set(
    flagList(rawArgs, '--exclude=').map((s) => normalizePath(s, root, cwd)),
  );

  const absLcov = path.isAbsolute(lcovPath) ? lcovPath : path.join(cwd, lcovPath);
  if (!existsSync(absLcov)) {
    console.error(`Arquivo de cobertura não encontrado: ${lcovPath}`);
    process.exit(1);
  }

  let lcov;
  let added;
  try {
    lcov = parseLcov(readFileSync(absLcov, 'utf8'), root, cwd);
    // Mesmo critério do evaluateDiffCoverage: fora do LCOV e de --require-dirs, não conta.
    const isRelevant = (file) =>
      !excludedFiles.has(file) &&
      (lcov.lines.has(file) || isRequiredMissingFile(file, requireDirs));
    added = collectAddedLines(baseRef, cwd, root, isRelevant);
  } catch (err) {
    console.error(err instanceof Error ? err.message : String(err));
    process.exit(1);
  }

  const failures = evaluateDiffCoverage({ lcov, added, lcovPath, requireDirs, excludedFiles });
  if (failures.length > 0) {
    console.error(`Diff coverage falhou (${failures.length} pendência(s) contra ${baseRef}):`);
    for (const msg of failures) console.error(`  - ${msg}`);
    process.exit(1);
  }

  console.log(`Diff coverage OK (100% das linhas e branches alteradas contra ${baseRef}).`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main();
}
