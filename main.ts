import { copyFile, mkdir, stat } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const source = join(dirname(fileURLToPath(import.meta.url)), 'entry.png');
const output = resolve(process.env.MAKEFUN_OUTPUT_DIR || '/output');
const destination = join(output, 'entry.png');

try {
  let sourceInfo;
  try {
    sourceInfo = await stat(source);
  } catch (error) {
    if (error.code === 'ENOENT') {
      throw new Error(`Poster not found: ${source}. Run draw_poster.py first.`);
    }
    throw error;
  }
  if (!sourceInfo.isFile()) {
    throw new Error(`Poster is not a regular file: ${source}`);
  }

  await mkdir(output, { recursive: true });
  await copyFile(source, destination);
  const { size } = await stat(destination);
  console.log(`${destination} (${size} bytes)`);
} catch (error) {
  console.error(`Unable to write entry.png: ${error instanceof Error ? error.message : String(error)}`);
  process.exitCode = 1;
}
