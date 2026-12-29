const { readFileSync } = require('node:fs');

function bloodFile(filename, assignment) {
  function readVersion(contents) {
    const matches = [...contents.matchAll(assignment)];
    if (matches.length !== 1) {
      throw new Error(`Expected one version declaration in ${filename}`);
    }
    return matches[0][1];
  }

  return {
    filename,
    updater: {
      readVersion,
      writeVersion(contents, version) {
        const current = readVersion(contents);
        return contents.replace(assignment, line =>
          line.replace(current, version));
      },
    },
  };
}

const bloodFiles = [
  bloodFile('src/package.blood', /^ *version: "([^"\r\n]+)" *$/gm),
  bloodFile('src/cli.blood', /^priv const VERSION: str = "([^"\r\n]+)" *$/gm),
];

// The release tool can warn and skip an unreadable bump target. Fail the
// release before committing if any target is missing or out of sync.
if (require.main === module) {
  const { version } = require('./package.json');
  const lock = require('./package-lock.json');
  const versions = [lock.version, lock.packages[''].version];
  for (const { filename, updater } of bloodFiles) {
    versions.push(updater.readVersion(readFileSync(filename, 'utf8')));
  }
  if (!version || versions.some(value => value !== version)) {
    throw new Error('Blood and npm versions must match');
  }
}

module.exports = {
  packageFiles: ['package.json'],
  bumpFiles: ['package.json', 'package-lock.json', ...bloodFiles],
  scripts: {
    prebump: 'node .versionrc.cjs',
    postbump: 'node .versionrc.cjs',
  },
  types: [
    { type: 'feat', section: 'Features' },
    { type: 'fix', section: 'Bug Fixes' },
    { type: 'perf', section: 'Performance Improvements' },
    { type: 'docs', section: 'Documentation', effect: 'changelog' },
    // Older changelog presets use the boolean hidden flag.
    { type: 'refactor', section: 'Refactor', effect: 'hidden', hidden: true },
    { type: 'build', section: 'Build', effect: 'hidden', hidden: true },
    { type: 'ci', section: 'Continuous Integration',
      effect: 'hidden', hidden: true },
    { type: 'chore', section: 'Maintenance', effect: 'hidden', hidden: true },
    { type: 'style', section: 'Code Style', effect: 'hidden', hidden: true },
    { type: 'test', section: 'Tests', effect: 'hidden', hidden: true },
  ],
};
