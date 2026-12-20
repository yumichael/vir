import { execFileSync } from 'node:child_process';
import { existsSync, lstatSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join, relative, resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';

const git = (...args) => execFileSync('git', args, { encoding: 'utf8', maxBuffer: 128 * 1024 * 1024 });
const names = output => output.split('\0').filter(Boolean);
const markdown = path => /\.(md|markdown|mdown|mdwn|mkd|mkdn|mdx|qmd|rmd)$/.test(path);
const active = (path, ignored) => markdown(path) && !ignored.has(path) &&
  !path.startsWith('archives/') && !path.split('/').includes('_vendor');

async function main() {
  const [modules, ...args] = process.argv.slice(2);
  const moduleRoot = resolve(modules);
  const staged = args[0] === '--staged';
  if (staged) args.shift();
  const root = git('rev-parse', '--show-toplevel').trimEnd();
  const selected = args.map(path => relative(root, resolve(path)));
  process.chdir(root);
  const ignored = new Set(names(git('ls-files', '--cached', '--ignored', '--exclude-standard', '-z')));
  const candidates = staged ? selected : names(git('ls-files', '--cached', '--others', '--exclude-standard', '-z'));
  const paths = [...new Set(candidates)].filter(path => active(path, ignored) &&
    (staged || !selected.length || selected.some(prefix => prefix === '' || path === prefix || path.startsWith(prefix + sep))));
  let checkMath;
  let failed = false;
  let checked = 0;
  for (const path of paths) {
    let source;
    if (staged) {
      source = git('show', ':' + path);
    } else {
      try {
        if (!lstatSync(path).isFile()) continue;
        source = readFileSync(path, 'utf8');
      } catch (error) {
        if (error.code === 'ENOENT') continue;
        throw error;
      }
    }
    if (!checkMath) {
      const unavailable = () => new Error("Markdown math checker is unavailable. Run 'scripts/setup-npm.sh'.");
      if (!existsSync(join(moduleRoot, 'markdown-math', 'package.json'))) throw unavailable();
      const require = createRequire(join(moduleRoot, 'package.json'));
      let entry;
      try {
        entry = require.resolve('markdown-math');
      } catch (error) {
        if (error.code !== 'MODULE_NOT_FOUND') throw error;
        throw unavailable();
      }
      ({ checkMath } = await import(pathToFileURL(entry).href));
    }
    checked++;
    for (const { line, rule, message } of checkMath(source, { render: true })) {
      console.error(`${path}:${line}: [${rule}] ${message}`);
      failed = true;
    }
  }
  if (!failed && checked) console.log(`Markdown math checks passed (${checked} files, including KaTeX rendering).`);
  if (failed) process.exitCode = 1;
}

try {
  await main();
} catch (error) {
  console.error(`Error checking Markdown math: ${error.message}`);
  process.exitCode = 1;
}
