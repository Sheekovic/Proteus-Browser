import { strict as assert } from 'node:assert';
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test } from 'node:test';

import { clearFingerprintReads, kindOf, readFingerprintReads, readsFile } from '../src/fingerprintReads.ts';

test('reads are gathered per site, the latest site first', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-reads-'));
  try {
    assert.deepEqual(await readFingerprintReads(dir), []);
    const file = readsFile(dir);
    await mkdir(dirname(file), { recursive: true });
    const lines = [
      { t: 1000, site: 'https://a.example', frame: 'https://a.example', reads: ['canvas.toDataURL', 'navigator.platform'] },
      { t: 3000, site: 'https://b.example', frame: 'https://b.example', reads: ['webgl.getParameter'] },
      { t: 2000, site: 'https://a.example', frame: 'https://tracker.example', reads: ['canvas.toDataURL', 'audio.startRendering'] },
    ];
    // The last line was cut short, as when the browser is killed mid-write.
    await writeFile(file, lines.map((line) => JSON.stringify(line)).join('\n') + '\n{"t":4000,"si');
    const sites = await readFingerprintReads(dir);
    assert.deepEqual(sites.map((site) => site.site), ['https://b.example', 'https://a.example']);
    const a = sites[1];
    assert.deepEqual(a.reads, { 'audio.startRendering': 1, 'canvas.toDataURL': 2, 'navigator.platform': 1 });
    assert.deepEqual(a.kinds, ['audio', 'canvas', 'navigator']);
    assert.deepEqual(a.frames, ['https://tracker.example']);
    assert.equal(a.first, 1000);
    assert.equal(a.last, 2000);
    await clearFingerprintReads(dir);
    assert.deepEqual(await readFingerprintReads(dir), []);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('each interface has a kind', () => {
  assert.equal(kindOf('canvas.measureText'), 'fonts');
  assert.equal(kindOf('canvas.getImageData'), 'canvas');
  assert.equal(kindOf('webgl.debugRendererInfo'), 'webgl');
  assert.equal(kindOf('window.devicePixelRatio'), 'screen');
  assert.equal(kindOf('speechSynthesis.getVoices'), 'voices');
  assert.equal(kindOf('permissions.query'), 'other');
});
