import assert from 'node:assert/strict';
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

import { aiPrompt, findSkill } from '../src/aiPrompt.ts';

test('the skill is found next to the manager of a Proteus folder, or in the repository', async () => {
  const folder = await mkdtemp(join(tmpdir(), 'proteus-skill-'));
  try {
    await mkdir(join(folder, 'manager'));
    assert.equal(await findSkill(join(folder, 'manager')), null);
    await mkdir(join(folder, '.claude', 'skills', 'proteus'), { recursive: true });
    await writeFile(join(folder, '.claude', 'skills', 'proteus', 'SKILL.md'), '');
    assert.equal(await findSkill(join(folder, 'manager')), join(folder, '.claude', 'skills', 'proteus', 'SKILL.md'));
    await mkdir(join(folder, 'skill', 'proteus'), { recursive: true });
    await writeFile(join(folder, 'skill', 'proteus', 'SKILL.md'), '');
    assert.equal(await findSkill(join(folder, 'manager')), join(folder, 'skill', 'proteus', 'SKILL.md'));
  } finally {
    await rm(folder, { recursive: true, force: true });
  }
});

test('the prompt names the skill, the addresses and the driver of this computer', () => {
  const skill = join('C:', 'Proteus', 'skill', 'proteus', 'SKILL.md');
  const { prompt } = aiPrompt('http://127.0.0.1:5310', skill, 'C:\\Proteus\\kernel\\chrome.exe');
  assert.ok(prompt.includes(`Read the Proteus skill first and follow it: ${skill}`));
  assert.ok(prompt.includes('ws://127.0.0.1:5310/api/profiles/<id>/cdp?start=1'));
  assert.ok(prompt.includes('http://127.0.0.1:5310/mcp'));
  assert.ok(prompt.includes('chromedriver.exe'));
  assert.ok(prompt.includes('?hand=0'));
  const without = aiPrompt('http://127.0.0.1:5310', null, '/opt/Proteus/kernel/chrome').prompt;
  assert.ok(without.includes('not on this computer'));
  assert.match(without, /chromedriver,/);
});
