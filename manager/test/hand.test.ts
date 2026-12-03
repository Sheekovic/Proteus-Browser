import assert from 'node:assert/strict';
import { test } from 'node:test';
import { keyFor, pointIn, pointerPath, pressMs, travelMs, typingPace, wheelSteps } from '../src/hand.ts';

/** Numbers that look random and are the same in every run. */
function seeded(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

test('a hand clicks inside its target, not at its exact middle and never on its edge', () => {
  const random = seeded(1);
  const box = { x: 100, y: 200, width: 80, height: 30 };
  const points = Array.from({ length: 300 }, () => pointIn(box, random));
  for (const point of points) {
    assert.ok(point.x >= 108 && point.x <= 172, `x ${point.x}`);
    assert.ok(point.y >= 203 && point.y <= 227, `y ${point.y}`);
  }
  assert.ok(new Set(points.map((point) => Math.round(point.x))).size > 20, 'the places differ');
});

test('the pointer travels a curved way that ends at the target, slow at both ends', () => {
  const random = seeded(2);
  const from = { x: 50, y: 60 }, to = { x: 900, y: 500 };
  const path = pointerPath(from, to, 40, random);
  assert.ok(path.length >= 20, `${path.length} places`);
  assert.deepEqual({ x: path.at(-1)!.x, y: path.at(-1)!.y }, to);
  // Off the straight line somewhere on the way.
  const length = Math.hypot(to.x - from.x, to.y - from.y);
  const off = (point: { x: number; y: number }) => Math.abs((to.x - from.x) * (from.y - point.y) - (from.x - point.x) * (to.y - from.y)) / length;
  assert.ok(Math.max(...path.map(off)) > 5, 'the way is bent');
  // The first and the last strides are shorter than one in the middle.
  const stride = (i: number) => Math.hypot(path[i].x - path[i - 1].x, path[i].y - path[i - 1].y);
  const middle = Math.floor(path.length / 2);
  assert.ok(stride(1) < stride(middle) && stride(path.length - 1) < stride(middle));
  for (const step of path) assert.ok(step.waitMs >= 1);
  const total = path.reduce((sum, step) => sum + step.waitMs, 0);
  assert.ok(total > 150 && total < 2000, `${total} ms`);
});

test('a far or a small target takes a hand longer', () => {
  const mean = (run: () => number) => Array.from({ length: 400 }, run).reduce((a, b) => a + b, 0) / 400;
  const random = seeded(3);
  const near = mean(() => travelMs({ x: 0, y: 0 }, { x: 60, y: 0 }, 40, random));
  const far = mean(() => travelMs({ x: 0, y: 0 }, { x: 1200, y: 0 }, 40, random));
  const small = mean(() => travelMs({ x: 0, y: 0 }, { x: 1200, y: 0 }, 6, random));
  assert.ok(near < far && far < small, `${near} ${far} ${small}`);
});

test('a pointer already at its target only waits', () => {
  const path = pointerPath({ x: 10, y: 10 }, { x: 10.5, y: 10 }, 20, seeded(4));
  assert.equal(path.length, 1);
});

test('keys are pressed one after another at an uneven pace', () => {
  const random = seeded(5);
  const text = 'Hello there. This is typed by a hand, not put in at once.';
  const pace = typingPace(text, random);
  assert.equal(pace.length, text.length);
  for (const key of pace) {
    assert.ok(key.waitMs >= 35 && key.waitMs <= 2500);
    assert.ok(key.holdMs >= 30 && key.holdMs <= 170);
  }
  assert.ok(new Set(pace.map((key) => key.waitMs)).size > 20, 'no even rhythm');
  const press = Array.from({ length: 100 }, () => pressMs(random));
  assert.ok(Math.min(...press) >= 35 && Math.max(...press) <= 190);
});

test('a wheel scrolls in notches that add up to the distance, either way', () => {
  const random = seeded(6);
  const down = wheelSteps(1234, random);
  assert.equal(down.reduce((sum, step) => sum + step.delta, 0), 1234);
  assert.ok(down.every((step) => step.delta > 0 && step.delta <= 100 && step.waitMs >= 12));
  const up = wheelSteps(-350, random);
  assert.equal(up.reduce((sum, step) => sum + step.delta, 0), -350);
  assert.deepEqual(wheelSteps(0, random), []);
});

test('each character names the key of a US keyboard that types it', () => {
  assert.deepEqual(keyFor('a'), { key: 'a', code: 'KeyA', keyCode: 65, shift: false, text: 'a' });
  assert.deepEqual(keyFor('A'), { key: 'A', code: 'KeyA', keyCode: 65, shift: true, text: 'A' });
  assert.deepEqual(keyFor('7'), { key: '7', code: 'Digit7', keyCode: 55, shift: false, text: '7' });
  assert.deepEqual(keyFor('@'), { key: '@', code: 'Digit2', keyCode: 50, shift: true, text: '@' });
  assert.deepEqual(keyFor('?'), { key: '?', code: 'Slash', keyCode: 191, shift: true, text: '?' });
  assert.equal(keyFor(' ')!.code, 'Space');
  assert.equal(keyFor('\n')!.key, 'Enter');
  assert.equal(keyFor('\t')!.key, 'Tab');
  assert.equal(keyFor('ع'), undefined);
});
