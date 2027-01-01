// Downloads TinyASR (Apache-2.0), which turns speech into text in the browser, into public/voice.
// The version is fixed and every file is checked, because this code runs on the assistant's page.
// https://github.com/dkaraush/tinyasr
import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { gunzipSync } from "node:zlib";

const VERSION = "82df8aaa266baacd80f54f80459028dd24e55b31";
const SOURCE = `https://raw.githubusercontent.com/dkaraush/tinyasr/${VERSION}`;
const FOLDER = new URL("../public/voice/", import.meta.url);
// The checksums are of the files as saved, after unpacking.
const FILES = [
  ["web/tinyasr-relaxed.wasm", "tinyasr-relaxed.wasm", "02f5b68c069a71596817992adfdfeb1657e979b39fdb9463c48ecbef7acf1e1d"],
  ["web/tinyasr.wasm", "tinyasr.wasm", "feaf674f85b66ff80243397f3c10f103d5eef92ffae277490601ea45af2eb0e7"],
  ["models/en-ru-uk.tzf.gz", "english.tzf", "78ab8bfdf294829dcc804ec9403283bb9ce4e69483ea59812c49ea5934b7ee69"],
  ["models/silero_vad.onnx.gz", "silero_vad.onnx", "f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31"],
];

const sumOf = (bytes) => createHash("sha256").update(bytes).digest("hex");

await mkdir(FOLDER, { recursive: true });
await Promise.all(
  FILES.map(async ([path, name, sum]) => {
    const saved = await readFile(new URL(name, FOLDER)).catch(() => null);
    if (saved && sumOf(saved) === sum) return console.log(`${name}: already there`);

    const response = await fetch(`${SOURCE}/${path}`);
    if (!response.ok) throw new Error(`${path}: the download failed (${response.status})`);
    const sent = Buffer.from(await response.arrayBuffer());
    const bytes = path.endsWith(".gz") ? gunzipSync(sent) : sent;
    if (sumOf(bytes) !== sum) throw new Error(`${path}: the checksum is wrong, so it wasn't saved`);
    await writeFile(new URL(name, FOLDER), bytes);
    console.log(`${name}: downloaded`);
  }),
);
