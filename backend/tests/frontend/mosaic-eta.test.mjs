import test from 'node:test';
import assert from 'node:assert/strict';
import { estimateMosaicSeconds } from '../../../api-integration.js';

test('mosaic ETA appears only after enough recent progress', () => {
  const now = 200_000;
  assert.equal(estimateMosaicSeconds([{progress:35,at:0}], 35, now), null);
  assert.equal(estimateMosaicSeconds([
    {progress:45,at:100_000}, {progress:55,at:160_000},
  ], 55, 160_000), 270);
  assert.equal(estimateMosaicSeconds([
    {progress:45,at:100_000}, {progress:55,at:160_000},
  ], 55, 300_001), null);
  assert.equal(estimateMosaicSeconds([
    {progress:75,at:100_000}, {progress:82,at:160_000},
  ], 82, 160_000), null);
});
