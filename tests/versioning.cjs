// Compare the source checkout with the release tool's disposable patch build.
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const source = path.resolve(__dirname, '..');
const candidate = fs.realpathSync(process.argv[2]);
assert.notEqual(candidate, source);
const config = require('../.versionrc.cjs');
const read = (dir, file) => fs.readFileSync(path.join(dir, file), 'utf8');
const manifest = dir => JSON.parse(read(dir, 'package.json'));
const original = manifest(source).version;
const [major, minor, patch] = original.split('.');
const expected = `${major}.${minor}.${Number(patch) + 1}`;
const files = ['package.json', 'package-lock.json',
  'src/package.blood', 'src/cli.blood'];

function check(dir, valid) {
  const result = spawnSync(process.execPath, ['.versionrc.cjs'], {
    cwd: dir, encoding: 'utf8',
  });
  if (valid) {
    assert.equal(result.status, 0, result.stderr);
  } else {
    assert.equal(result.status, 1);
    assert.match(result.stderr, /Blood and npm versions must match/);
  }
}

check(source, true);
check(candidate, true);
assert.equal(manifest(candidate).version, expected);
assert.equal(fs.existsSync(path.join(candidate, 'CHANGELOG.md')), false);
for (const { filename, updater } of config.bumpFiles.slice(2)) {
  const before = read(source, filename);
  const after = read(candidate, filename);
  assert.equal(updater.readVersion(after), expected);
  assert.equal(updater.writeVersion(after, original), before);
  assert.throws(() => updater.readVersion(''), /Expected one version/);
  assert.throws(() => updater.readVersion(`${before}\n${before}`),
    /Expected one version/);
}

// Mix unmodified files from the two builds to simulate a skipped target.
const fixture = fs.mkdtempSync(path.join(os.tmpdir(), 'bloodflow-drift-'));
try {
  fs.mkdirSync(path.join(fixture, 'src'));
  for (const stale of files) {
    for (const file of ['.versionrc.cjs', ...files]) {
      fs.copyFileSync(path.join(file === stale ? source : candidate, file),
        path.join(fixture, file));
    }
    check(fixture, false);
  }
} finally {
  fs.rmSync(fixture, { recursive: true, force: true });
}
console.log(`Verified patch rehearsal ${original} -> ${expected} and drift checks`);
