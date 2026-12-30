import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const currentDir = dirname(fileURLToPath(import.meta.url));
const webRoot = resolve(currentDir, '..');
const sourcePath = resolve(webRoot, '..', 'data', 'live', 'risk_snapshot.json');
const targets = [
  resolve(webRoot, 'public', 'data', 'risk_snapshot.json'),
  resolve(webRoot, 'src', 'data', 'bundled_snapshot.json'),
];

if (!existsSync(sourcePath)) {
  throw new Error(`Missing source snapshot at ${sourcePath}`);
}

const rawBytes = readFileSync(sourcePath);
const parsed = JSON.parse(rawBytes.toString('utf-8'));

if (
  typeof parsed !== 'object' ||
  parsed === null ||
  parsed.schema_version !== 1 ||
  typeof parsed.as_of_date !== 'string'
) {
  throw new Error('Invalid risk_snapshot.json schema during sync');
}

const sourceHash = createHash('sha256').update(rawBytes).digest('hex');

for (const targetPath of targets) {
  mkdirSync(dirname(targetPath), { recursive: true });
  const needsCopy =
    !existsSync(targetPath) ||
    createHash('sha256').update(readFileSync(targetPath)).digest('hex') !==
      sourceHash;
  if (needsCopy) {
    copyFileSync(sourcePath, targetPath);
  }
}

console.log(
  `Synced risk_snapshot.json (as_of=${parsed.as_of_date}, sha256=${sourceHash.slice(0, 12)})`,
);
