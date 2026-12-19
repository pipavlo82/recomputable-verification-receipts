// The replay copies this file next to the hash-checked upstream verifier.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { verify } from './verify.mjs';

const { vectors } = JSON.parse(readFileSync('test-vectors.json', 'utf8'));
const find = id => vectors.find(v => v.id === id);
const good = find('01');
const missing = find('31');
const other = find('34');
for (const control of [good, missing]) {
  assert.deepEqual(control.envelope, other.envelope);
  assert.equal(control.observation_hex, other.observation_hex);
  assert.equal(control.fixtures.eth_chainId, other.fixtures.eth_chainId);
}
assert.deepEqual({ ...missing.fixtures, provider_mode: 'return_fixture' }, other.fixtures);
assert.equal(missing.fixtures.provider_mode, undefined);

async function check(v, direct) {
  const { receipt, eth_chainId } = v.fixtures;
  const observation = Buffer.from(v.observation_hex.slice(2), 'hex');
  const provider = {
    eth_chainId: async () => eth_chainId,
    eth_getTransactionReceipt: async hash => {
      assert.equal(hash, v.envelope.tx_hash);
      return (direct || hash === receipt.transactionHash) ? receipt : null;
    },
  };
  return verify(v.envelope, observation, provider);
}

// The constants vector is exercised by the upstream runner, not by verify().
const cases = vectors.filter(v => v.expect !== 'constants');
assert.equal(cases.length, 33);
assert.equal(cases.filter(v => v.expect === 'reject').length, 27);
const lookups = {};
for (const mode of ['published', 'indexed', 'direct']) {
  const pair = {};
  const reasonDifferences = [];
  for (const v of cases) {
    const direct = mode === 'direct' ||
      (mode === 'published' && v.fixtures.provider_mode === 'return_fixture');
    const result = await check(v, direct);
    assert.equal(result.valid, v.expect === 'pass', v.id);
    if (!result.valid && result.reason !== v.reject_reason) reasonDifferences.push(v.id);
    if (v === missing || v === other) pair[v.id] = result.reason;
  }
  assert.deepEqual(reasonDifferences, { published: [], indexed: ['34'], direct: ['31'] }[mode]);
  lookups[mode] = { verdictsMatched: cases.length, reasonDifferences, pair };
}

// Keep direct delivery fixed. Only the returned transactionHash changes.
const matched = structuredClone(other);
matched.fixtures.receipt.transactionHash = other.envelope.tx_hash;
assert.deepEqual(matched.fixtures.receipt, good.fixtures.receipt);
const before = await check(other, true);
const after = await check(matched, true);
assert.deepEqual(before, { valid: false, reason: 'receipt_tx_hash_mismatch' });
assert.deepEqual(after, { valid: true });
console.log(JSON.stringify({ lookups, directControl: { before, after } }));
