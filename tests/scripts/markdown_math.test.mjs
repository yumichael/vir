import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
const runner = join(root, 'scripts/check-markdown-math');
const valid = '# Title\n\npre- $k$-post.\n';
const incompatible = '# Title\n\nword-$k$\n';
const unrenderable = '# Title\n\n$\\unknownVirCommand{x}$\n';

test('math checker validates the index and selected active working-tree documents', () => {
  const repo = mkdtempSync(join(tmpdir(), 'vir-math-test-'));
  try {
    const git = (...args) => execFileSync('git', args, { cwd: repo });
    git('init', '-q');
    const write = (path, source) => {
      const file = join(repo, path);
      mkdirSync(dirname(file), { recursive: true });
      writeFileSync(file, source);
    };
    const run = (...args) => spawnSync(runner, args, {
      cwd: repo, encoding: 'utf8',
      env: { ...process.env, VIR_NODE: process.execPath, VIR_NODE_MODULES: join(root, 'node_modules') },
    });
    const file = 'docs/with spaces and 雨\nnewline.markdown';
    write('.gitignore', 'scratch/\n');
    write(file, unrenderable);
    write('unchanged.md', incompatible);
    write('archives/old.md', unrenderable);
    write('src/_vendor/old.md', unrenderable);
    write('scratch/ignored.md', unrenderable);
    git('add', '--', '.gitignore', file, 'unchanged.md', 'archives/old.md', 'src/_vendor/old.md');
    git('add', '-f', '--', 'scratch/ignored.md');
    write(file, valid);
    const staged = run('--staged', file);
    assert.equal(staged.status, 1, staged.stderr);
    assert.ok(staged.stderr.includes(file + ':3: [MATH008]'), staged.stderr);
    const selected = run('docs');
    assert.equal(selected.status, 0, selected.stderr);
    assert.match(selected.stdout, /1 files/);
    const all = run('.');
    assert.equal(all.status, 1, all.stderr);
    assert.match(all.stderr, /unchanged\.md:3: \[MATH002\]/);
    assert.doesNotMatch(all.stderr, /MATH008/);
    git('add', '--', file);
    write(file, unrenderable);
    const validIndex = run('--staged', file);
    assert.equal(validIndex.status, 0, validIndex.stderr);
    assert.doesNotMatch(validIndex.stderr, /MATH/);
    const invalidWorktree = run(file);
    assert.equal(invalidWorktree.status, 1, invalidWorktree.stderr);
    assert.match(invalidWorktree.stderr, /MATH008/);
    write(file, valid);
    write('new.md', unrenderable);
    const untracked = run('new.md');
    assert.equal(untracked.status, 1, untracked.stderr);
    assert.match(untracked.stderr, /MATH008/);
  } finally {
    rmSync(repo, { recursive: true, force: true });
  }
});

test('missing Node reports the optional npm setup command', () => {
  const result = spawnSync(runner, ['.'], {
    cwd: root, encoding: 'utf8',
    env: { ...process.env, VIR_NODE: '/nonexistent/vir-test-node' },
  });
  assert.equal(result.status, 1, result.stderr);
  assert.match(result.stderr, /scripts\/setup-npm\.sh/);
});

test('missing checker reports setup instead of falling back to a different installation', () => {
  const result = spawnSync(runner, ['README.md'], {
    cwd: root, encoding: 'utf8',
    env: { ...process.env, VIR_NODE: process.execPath, VIR_NODE_MODULES: join(root, 'missing-node-modules') },
  });
  assert.equal(result.status, 1, result.stderr);
  assert.match(result.stderr, /Markdown math checker is unavailable/);
  assert.match(result.stderr, /scripts\/setup-npm\.sh/);
});
