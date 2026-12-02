#!/usr/bin/env node
/**
 * Quality Guard — Diff Coverage Gate (100% das linhas e branches alteradas).
 *
 * Lê `coverage/lcov.info` (Vitest/Jest/c8/Istanbul) e compara contra
 * `git diff -U0 -M <baseRef>...HEAD`.
 *
 * Uso:
 *   node scripts/check-diff-coverage.mjs [lcovPath] [baseRef] \
 *     [--require-dirs=src/,lib/] [--exclude=src/types.ts,src/index.ts]
 */
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';

const ROOT = process.cwd();
const rawArgs = process.argv.slice(2);
const positional = rawArgs.filter((a) => !a.startsWith('--'));
const lcovPath = positional[0] || 'coverage/lcov.info';
const baseRef =
  positional[1] ||
  (process.env.GITHUB_BASE_REF ? `origin/${process.env.GITHUB_BASE_REF}` : 'origin/main');

function flagList(prefix) {
  const found = rawArgs.find((a) => a.startsWith(prefix));
  if (!found) return [];
  return found
    .slice(prefix.length)
    .split(',')
    .map((s) => s.trim().replaceAll('\\', '/').replace(/^\.\//, ''))
    .filter(Boolean);
}

const requireDirs = flagList('--require-dirs=').map((s) => (s.endsWith('/') ? s : `${s}/`));
const excludedFiles = new Set(flagList('--exclude='));

if (!existsSync(lcovPath)) {
  console.error(`Arquivo de cobertura não encontrado: ${lcovPath}`);
  process.exit(1);
}

try {
  execFileSync('git', ['rev-parse', '--verify', '--quiet', baseRef], { stdio: 'ignore' });
} catch {
  console.error(`Base "${baseRef}" não encontrada. Use checkout com fetch-depth: 0.`);
  process.exit(1);
}

function normalize(filePath) {
  const rel = path.isAbsolute(filePath) ? path.relative(ROOT, filePath) : filePath;
  return rel.replaceAll('\\', '/').replace(/^\.\//, '');
}

function parseLcov(text) {
  const lines = new Map(); // file -> Map<lineNo, maxHits>
  const branches = new Map(); // file -> Map<"line:block:branch", maxTaken>
  let cur = null;
  for (const raw of text.split(/\r?\n/)) {
    if (raw.startsWith('SF:')) {
      cur = normalize(raw.slice(3).trim());
      if (!lines.has(cur)) lines.set(cur, new Map());
      if (!branches.has(cur)) branches.set(cur, new Map());
    } else if (raw.startsWith('DA:') && cur) {
      const [ln, hits] = raw.slice(3).split(',');
      const n = Number(ln);
      const h = Number(hits);
      lines.get(cur).set(n, Math.max(lines.get(cur).get(n) ?? 0, h));
    } else if (raw.startsWith('BRDA:') && cur) {
      const [ln, blk, br, taken] = raw.slice(5).split(',');
      const key = `${ln}:${blk}:${br}`;
      const hits = taken === '-' ? 0 : Number(taken);
      const map = branches.get(cur);
      map.set(key, Math.max(map.get(key) ?? 0, hits));
    } else if (raw === 'end_of_record') {
      cur = null;
    }
  }
  return { lines, branches };
}

function addedLinesByFile(base) {
  const diff = execFileSync(
    'git',
    ['-c', 'core.quotepath=false', 'diff', '-U0', '-M', `${base}...HEAD`],
    { encoding: 'utf8', maxBuffer: 20 * 1024 * 1024 },
  );
  const added = new Map();
  let file = null;
  let lineNo = 0;
  for (const row of diff.split(/\r?\n/)) {
    if (row.startsWith('+++ b/')) {
      file = row.slice(6).replace(/\t$/, '');
    } else if (row.startsWith('+++ ')) {
      file = null;
    } else if (row.startsWith('@@ ') && file) {
      const match = /\+(\d+)/.exec(row);
      lineNo = match ? Number(match[1]) : 0;
    } else if (row.startsWith('+') && !row.startsWith('+++') && file && lineNo > 0) {
      if (!added.has(file)) added.set(file, []);
      added.get(file).push(lineNo++);
    } else if (row.startsWith(' ') && file && lineNo > 0) {
      lineNo++;
    }
  }
  return added;
}

const { lines, branches } = parseLcov(readFileSync(lcovPath, 'utf8'));
const added = addedLinesByFile(baseRef);
const failures = [];

for (const [file, nums] of added.entries()) {
  if (excludedFiles.has(file)) continue;
  const fileLines = lines.get(file);
  if (!fileLines) {
    const isRequired =
      requireDirs.some((dir) => file.startsWith(dir)) &&
      /\.[cm]?[jt]sx?$/.test(file) &&
      !/(\.d\.ts|\.(test|spec)\.[cm]?[jt]sx?)$/.test(file);
    if (isRequired) {
      failures.push(`${file} — arquivo alterado ausente do ${lcovPath}`);
    }
    continue;
  }

  const unexercisedByLine = new Map();
  for (const [key, hits] of (branches.get(file) ?? new Map()).entries()) {
    if (hits === 0) {
      const ln = Number(key.split(':')[0]);
      unexercisedByLine.set(ln, (unexercisedByLine.get(ln) ?? 0) + 1);
    }
  }

  for (const n of nums) {
    if (fileLines.get(n) === 0) {
      failures.push(`${file}:${n} — linha adicionada sem cobertura (0 hits)`);
    } else if (unexercisedByLine.get(n)) {
      failures.push(`${file}:${n} — ${unexercisedByLine.get(n)} branch(es) não exercitada(s)`);
    }
  }
}

if (failures.length > 0) {
  console.error(`Diff coverage falhou (${failures.length} pendência(s) contra ${baseRef}):`);
  for (const msg of failures) console.error(`  - ${msg}`);
  process.exit(1);
}

console.log(`Diff coverage OK (100% das linhas e branches alteradas contra ${baseRef}).`);
