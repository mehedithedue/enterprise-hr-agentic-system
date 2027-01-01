/**
 * Turns speech into text with TinyASR, inside this browser. The recording is never sent anywhere.
 * It runs in a worker because the model keeps a processor busy, which would freeze the page.
 */

/** The functions of the WebAssembly file that are used here. Every pointer is a place in its memory. */
interface TinyAsr {
  memory: WebAssembly.Memory;
  tinyasr_alloc(size: number): number;
  tinyasr_dealloc(pointer: number, size: number): void;
  tinyasr_load(
    model: number,
    modelSize: number,
    detector: number,
    detectorSize: number,
    error: number,
    errorSize: number,
  ): number;
  tinyasr_file_new(
    models: number,
    language: number,
    beam: number,
    error: number,
    errorSize: number,
  ): number;
  tinyasr_file_push(file: number, audio: number, samples: number): void;
  tinyasr_file_finish(file: number): void;
  tinyasr_file_next(file: number): number;
  tinyasr_file_free(file: number): void;
}

const ERROR_SIZE = 512;
const BEST = 0; // The library's own, more exact setting

const loading = load();
loading.catch(() => {}); // Told when there is a recording to answer

self.onmessage = async ({ data }: MessageEvent<Float32Array>) => {
  try {
    self.postMessage({ text: (await loading)(data) });
  } catch (error) {
    console.error(error);
    self.postMessage({ failed: true });
  }
};

async function download(name: string): Promise<Uint8Array<ArrayBuffer>> {
  const response = await fetch(`/voice/${name}`);
  if (!response.ok) throw new Error(`/voice/${name} is missing. Run make voice.`);
  return new Uint8Array(await response.arrayBuffer());
}

async function load(): Promise<(audio: Float32Array) => string> {
  const [fast, model, detector] = await Promise.all([
    download("tinyasr-relaxed.wasm"),
    download("english.tzf"),
    download("silero_vad.onnx"),
  ]);
  // About twice as fast, but some browsers can't run it yet.
  const code = WebAssembly.validate(fast) ? fast : await download("tinyasr.wasm");
  const { instance } = await WebAssembly.instantiate(code, {
    env: { now: () => performance.now() / 1000 },
  });
  const asr = instance.exports as unknown as TinyAsr;

  // Its memory can move when it grows, so it is looked up again each time.
  const memory = () => new Uint8Array(asr.memory.buffer);
  function inside<T>(bytes: Uint8Array, use: (pointer: number) => T): T {
    const pointer = asr.tinyasr_alloc(bytes.length);
    memory().set(bytes, pointer);
    try {
      return use(pointer);
    } finally {
      asr.tinyasr_dealloc(pointer, bytes.length);
    }
  }
  function textAt(pointer: number): string {
    const bytes = memory();
    return new TextDecoder().decode(bytes.subarray(pointer, bytes.indexOf(0, pointer)));
  }
  /** Runs something that gives back 0 and a reason when it fails. */
  const orThrow = (make: (error: number) => number) =>
    inside(new Uint8Array(ERROR_SIZE), (error) => {
      const made = make(error);
      if (!made) throw new Error(textAt(error));
      return made;
    });

  const models = inside(model, (m) =>
    inside(detector, (d) =>
      orThrow((error) =>
        asr.tinyasr_load(m, model.length, d, detector.length, error, ERROR_SIZE),
      ),
    ),
  );

  return (audio) => {
    const file = inside(new TextEncoder().encode("en\0"), (language) =>
      orThrow((error) => asr.tinyasr_file_new(models, language, BEST, error, ERROR_SIZE)),
    );
    try {
      const bytes = new Uint8Array(audio.buffer, audio.byteOffset, audio.byteLength);
      inside(bytes, (pointer) => asr.tinyasr_file_push(file, pointer, audio.length));
      asr.tinyasr_file_finish(file);

      const words: string[] = [];
      for (let next = asr.tinyasr_file_next(file); next; next = asr.tinyasr_file_next(file)) {
        for (const word of JSON.parse(textAt(next)) as { text: string }[]) words.push(word.text);
      }
      return words.join(" ").trim();
    } finally {
      asr.tinyasr_file_free(file);
    }
  };
}
