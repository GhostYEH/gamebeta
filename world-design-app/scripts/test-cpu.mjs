import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { normalizeCpuRounds, CPU_STATIONS } from '../lib/cpu-spec.js';
import { applyCpuAction, createCpuRun } from '../game-vite/src/cpu/engine.ts';

const spec = JSON.parse(await readFile(new URL('../public/game/specs/cpu-datapath.demo.json', import.meta.url), 'utf8'));
const rounds = spec.mechanic.rounds;

test('CPU learner actions control execution and produce evidence only after valid writeback', () => {
  let run = createCpuRun(rounds);
  const dispatch = (action) => { run = applyCpuAction(run, action); };
  const initial = run;
  dispatch({ type: 'execute', opcode: 'ADD' });
  assert.equal(run, initial);
  dispatch({ type: 'fetch' });
  dispatch({ type: 'source', register: 1 });
  dispatch({ type: 'source', register: 3 });
  assert.deepEqual(run.selected, [1]);
  assert.equal(run.feedback.kind, 'error');
  dispatch({ type: 'source', register: 2 });
  dispatch({ type: 'execute', opcode: 'SUB' });
  assert.equal(run.result, null);
  dispatch({ type: 'execute', opcode: 'ADD' });
  assert.equal(run.result, 12);
  dispatch({ type: 'write', register: 2 });
  assert.equal(run.registers[2], 5);
  assert.equal(run.registers[3], 0);
  assert.equal(run.evidence.length, 0);
  dispatch({ type: 'write', register: 3 });
  assert.equal(run.registers[3], 12);
  assert.equal(run.evidence[0].mistakes, 3);
  dispatch({ type: 'next' });
  dispatch({ type: 'fetch' });
  dispatch({ type: 'source', register: 5 });
  dispatch({ type: 'source', register: 7 });
  dispatch({ type: 'execute', opcode: 'SUB' });
  assert.equal(run.result, -5);
  dispatch({ type: 'write', register: 10 });
  dispatch({ type: 'next' });
  assert.equal(run.stage, 'complete');
  assert.deepEqual(run.evidence.map(({ destination, result }) => [destination, result]), [[3, 12], [10, -5]]);
});

test('CPU rules reject unusable instructions, and the packaged task binds real devices', () => {
  assert.throws(() => normalizeCpuRounds([rounds[0], { ...rounds[1], opcode: 'MUL' }]));
  assert.throws(() => normalizeCpuRounds([rounds[0], { ...rounds[1], rd: 0 }]));
  assert.throws(() => normalizeCpuRounds([rounds[0], rounds[0]]));
  assert.deepEqual(spec.entities.map(({ assetId }) => assetId), CPU_STATIONS.map(({ assetId }) => assetId));
  assert.ok(spec.entities.every(({ assetId }) => spec.lessonDesign.assets.some((asset) => asset.id === assetId)));
});
