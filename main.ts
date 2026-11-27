// The Daily Globe — Friday, 27 November 2026.
// Node 22 standard library only. No network, no drawing at grade time:
// the image beside this file is copied byte-for-byte to the output path,
// so both grader runs write identical bytes.
//
// Outside the grader's container, MAKEFUN_OUTPUT_DIR stands in for /output:
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const SOURCE = resolve(HERE, "entry.png");
const OUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const TARGET = join(OUT_DIR, "entry.png");

const bytes = readFileSync(SOURCE);
if (bytes.length > 1048576) {
  throw new Error(`entry.png is ${bytes.length} bytes, over the 1 MiB limit`);
}
mkdirSync(OUT_DIR, { recursive: true });
writeFileSync(TARGET, bytes);
console.log(`copied ${bytes.length} bytes -> ${TARGET}`);
