import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';

const settings = JSON.parse(readFileSync(new URL('../.claude/settings.json', import.meta.url), 'utf8'));
const hook = settings.hooks.SessionStart[0].hooks[0];

test('SessionStart invokes Node directly and reads learnings without a Trail installation', (t) => {
  assert.equal(hook.command, 'node');
  assert.deepEqual(hook.args, ['${CLAUDE_PROJECT_DIR}/.trail/hook.cjs', 'session-start']);

  const fixture = mkdtempSync(join(tmpdir(), 'quality guard trail '));
  t.after(() => rmSync(fixture, { recursive: true, force: true }));
  const project = join(fixture, 'project with spaces');
  const learnings = join(project, '.trail', 'learnings');
  mkdirSync(learnings, { recursive: true });
  copyFileSync(fileURLToPath(new URL('../.trail/hook.cjs', import.meta.url)), join(project, '.trail', 'hook.cjs'));
  writeFileSync(join(learnings, 'fixture.md'), '---\ntitle: Shared learning fixture\nauthor: QA\n---\n');

  const preload = join(fixture, 'isolate.cjs');
  writeFileSync(preload, [
    'process.execPath = process.env.FIXTURE_NODE;',
    'require("node:child_process").execFileSync = (command) => { process.stderr.write(command); return ""; };',
  ].join('\n'));
  const env = Object.fromEntries(Object.entries(process.env).filter(([name]) =>
    !['PATH', 'NODE_PATH', 'NODE_OPTIONS', 'CLAUDE_PROJECT_DIR', 'TRAIL_HOME'].includes(name.toUpperCase())));
  const args = hook.args.map((arg) => arg.replace('${CLAUDE_PROJECT_DIR}', () => project));
  const result = spawnSync(process.execPath, ['--require', preload, ...args], {
    cwd: project,
    env: {
      ...env,
      PATH: '',
      TRAIL_HOME: join(fixture, 'empty-trail-home'),
      FIXTURE_NODE: join(fixture, 'runtime', 'bin', 'node'),
    },
    input: '{}',
    encoding: 'utf8',
    timeout: 5000,
  });

  assert.ifError(result.error);
  assert.equal(result.status, 0);
  assert.equal(result.stderr, '');
  const { hookSpecificOutput } = JSON.parse(result.stdout);
  assert.equal(hookSpecificOutput.hookEventName, 'SessionStart');
  assert.match(hookSpecificOutput.additionalContext, /Shared learning fixture/);
});
