import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';

const settings = JSON.parse(readFileSync(new URL('../.claude/settings.json', import.meta.url), 'utf8'));
const hook = settings.hooks.SessionStart[0].hooks[0];

const windows = process.platform === 'win32';
const trailPackage = '@trailhq/trail-code';

function setup(t) {
  const fixture = mkdtempSync(join(tmpdir(), 'quality guard trail '));
  t.after(() => rmSync(fixture, { recursive: true, force: true }));
  const project = join(fixture, 'project with spaces');
  const learnings = join(project, '.trail', 'learnings');
  mkdirSync(learnings, { recursive: true });
  copyFileSync(fileURLToPath(new URL('../.trail/hook.cjs', import.meta.url)), join(project, '.trail', 'hook.cjs'));
  writeFileSync(join(learnings, 'fixture.md'), '---\ntitle: Shared learning fixture\nauthor: QA\n---\n');

  const runtime = join(fixture, 'runtime');
  const node = join(runtime, 'bin', windows ? 'node.exe' : 'node');
  mkdirSync(dirname(node), { recursive: true });
  writeFileSync(node, '');
  const npm = join(runtime, windows ? 'bin' : 'lib', 'node_modules', 'npm', 'bin', 'npm-cli.js');
  const home = join(fixture, 'home');
  mkdirSync(home);
  const trace = join(fixture, 'queries.jsonl');
  const voltaHome = join(fixture, 'volta');
  const programFiles = join(fixture, 'Program Files');
  const volta = windows ? join(programFiles, 'Volta', 'volta.exe') : join(voltaHome, 'bin', 'volta');

  function run(responses = {}, event = hook.args[1]) {
    writeFileSync(trace, '');
    const preload = join(fixture, 'isolate.cjs');
    writeFileSync(preload, `
      const fs = require('node:fs');
      process.execPath = ${JSON.stringify(node)};
      process.env.PROGRAMFILES = ${JSON.stringify(programFiles)};
      require('node:os').homedir = () => ${JSON.stringify(home)};
      const responses = ${JSON.stringify(responses)};
      require('node:child_process').execFileSync = (command, args, options) => {
        fs.appendFileSync(${JSON.stringify(trace)}, JSON.stringify({
          command, args, shell: options.shell, cwd: options.cwd, timeout: options.timeout,
        }) + '\\n');
        return responses[args.slice(-2).join(' ')] ?? '';
      };
    `);
    const inherited = Object.fromEntries(Object.entries(process.env).filter(([name]) =>
      !['PATH', 'NODE_PATH', 'NODE_OPTIONS', 'CLAUDE_PROJECT_DIR', 'TRAIL_HOME', 'VOLTA_HOME',
        'PROGRAMFILES'].includes(name.toUpperCase())));
    const [script] = hook.args.map((arg) => arg.replace('${CLAUDE_PROJECT_DIR}', () => project));
    const result = spawnSync(process.execPath, ['--require', preload, script, event], {
      cwd: project,
      env: {
        ...inherited,
        PATH: '',
        TRAIL_HOME: join(fixture, 'empty-trail-home'),
        VOLTA_HOME: voltaHome,
      },
      input: '{}',
      encoding: 'utf8',
      timeout: 5000,
    });
    assert.ifError(result.error);
    assert.equal(result.status, 0);
    assert.equal(result.stderr, '');
    const calls = readFileSync(trace, 'utf8').split('\n').filter(Boolean).map((line) => JSON.parse(line));
    for (const call of calls) {
      assert.equal(call.shell, false);
      assert.equal(call.cwd, home);
      assert.equal(call.timeout, 500);
    }
    return { stdout: result.stdout, calls };
  }
  return { fixture, project, node, npm, volta, run };
}

function fixtureFile(path, content = '') {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, content);
}

function fakePackage(modules, version = '0.30.5', output = 'Trail loaded') {
  const pkg = join(modules, trailPackage);
  fixtureFile(join(pkg, 'package.json'), JSON.stringify({ name: trailPackage, version }));
  fixtureFile(join(pkg, 'dist', 'claude', 'hooks.js'),
    `module.exports.main = () => process.stdout.write(${JSON.stringify(output)});`);
}

test('SessionStart invokes Node directly and reads learnings without a Trail installation', (t) => {
  assert.equal(hook.command, 'node');
  assert.deepEqual(hook.args, ['${CLAUDE_PROJECT_DIR}/.trail/hook.cjs', 'session-start']);
  const { stdout, calls } = setup(t).run();
  assert.deepEqual(calls, []);
  const { hookSpecificOutput } = JSON.parse(stdout);
  assert.equal(hookSpecificOutput.hookEventName, 'SessionStart');
  assert.match(hookSpecificOutput.additionalContext, /Shared learning fixture/);
});

test('finds Trail in a custom npm prefix through the runtime npm CLI', (t) => {
  const { fixture, node, npm, run } = setup(t);
  const modules = join(fixture, 'custom npm prefix', 'node_modules');
  fixtureFile(npm);
  fakePackage(modules);
  const { stdout, calls } = run({ 'root -g': modules });
  assert.equal(stdout, 'Trail loaded');
  assert.deepEqual(calls.map(({ command, args }) => [command, args]), [[realpathSync(node), [realpathSync(npm), 'root', '-g']]]);
});

test('finds Trail through Volta after npm returns no matching package', (t) => {
  const { fixture, node, npm, volta, run } = setup(t);
  const prefix = join(fixture, 'Volta package');
  const modules = join(windows ? prefix : join(prefix, 'lib'), 'node_modules');
  const binary = join(fixture, 'Volta package', 'bin', windows ? 'trail.cmd' : 'trail');
  fixtureFile(npm);
  fixtureFile(volta);
  fixtureFile(binary);
  fakePackage(modules);
  const { stdout, calls } = run({ 'which trail': binary });
  assert.equal(stdout, 'Trail loaded', JSON.stringify(calls));
  assert.deepEqual(calls.map(({ command, args }) => [command, args]), [
    [realpathSync(node), [realpathSync(npm), 'root', '-g']],
    [realpathSync(volta), ['which', 'trail']],
    [realpathSync(volta), ['which', 'graft']],
  ]);
});

test('chooses the newer Volta package over an older checkout package', (t) => {
  const { fixture, project, node, npm, volta, run } = setup(t);
  fakePackage(join(project, 'node_modules'), '0.30.4', 'Older checkout Trail');

  const prefix = join(fixture, 'Volta package');
  const modules = join(windows ? prefix : join(prefix, 'lib'), 'node_modules');
  const binary = join(prefix, 'bin', windows ? 'trail.cmd' : 'trail');
  fixtureFile(npm);
  fixtureFile(volta);
  fixtureFile(binary);
  fakePackage(modules, '0.30.6', 'Newer Volta Trail');

  const { stdout, calls } = run({ 'which trail': binary });
  assert.equal(stdout, 'Newer Volta Trail');
  assert.deepEqual(calls.map(({ command, args }) => [command, args]), [
    [realpathSync(node), [realpathSync(npm), 'root', '-g']],
    [realpathSync(volta), ['which', 'trail']],
    [realpathSync(volta), ['which', 'graft']],
  ]);
});

test('keeps learnings available after failed global discovery and skips queries on pre-bash', (t) => {
  const { project, npm, volta, run } = setup(t);
  fixtureFile(npm);
  fixtureFile(volta);
  const local = join(project, 'fixture-root');
  mkdirSync(local);
  const { stdout, calls } = run({ 'root -g': local });
  assert.match(JSON.parse(stdout).hookSpecificOutput.additionalContext, /Shared learning fixture/);
  assert.equal(calls.length, 3);
  assert.deepEqual(calls.map(({ timeout }) => timeout), [500, 500, 500]);
  assert.deepEqual(run({}, 'pre-bash'), { stdout: '', calls: [] });
});
