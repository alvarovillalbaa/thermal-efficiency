// Explicit one-shot public metadata recovery; preserve the earlier curl failure.
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import crypto from 'node:crypto';

const stage = path.dirname(fileURLToPath(import.meta.url));
const out = path.resolve(stage, '../../docs/results/2026/11-19');

export async function recover() {
  const receipt = path.join(out, 'nist-hvac-node-metadata.json');
  try { await fs.access(receipt); throw new Error('exclusive recovery receipt exists'); }
  catch (e) { if (e.code !== 'ENOENT') throw e; }
  const url = 'https://s3.amazonaws.com/nist-netzero/2014-data-files/Metadata-hour.csv';
  const record = {url, transport: 'node_global_fetch', automatic_retries: 0,
    redirects: 'error', maximum_bytes: 131072, timeout_ms: 15000,
    earlier_curl_outcome_preserved: true, scientific_freeze_exists: false};
  try {
    const response = await fetch(url, {redirect: 'error', signal: AbortSignal.timeout(15000)});
    record.http_status = response.status;
    if (response.status !== 200) throw new Error('non200 metadata response');
    const reader = response.body.getReader(); const chunks = []; let bytes = 0;
    while (true) {
      const {done, value} = await reader.read(); if (done) break;
      bytes += value.byteLength;
      if (bytes > record.maximum_bytes) { await reader.cancel(); throw new Error('metadata byte cap'); }
      chunks.push(value);
    }
    const body = Buffer.concat(chunks);
    const target = path.join(stage, 'recovered/Metadata-hour.csv');
    await fs.mkdir(path.dirname(target), {recursive: true});
    await fs.writeFile(target, body, {flag: 'wx'});
    record.status = 'RECEIVED'; record.body = {path: 'recovered/Metadata-hour.csv', bytes: body.length,
      sha256: crypto.createHash('sha256').update(body).digest('hex')};
    record.content_type = response.headers.get('content-type');
  } catch (e) {
    record.status = 'FAILED'; record.error = String(e); record.cause_code = e.cause?.code ?? null;
  }
  await fs.writeFile(receipt, JSON.stringify(record, null, 2)+'\n', {flag: 'wx'});
  return record;
}
