import test from 'node:test';
import assert from 'node:assert/strict';
import { uploadWithProgress } from '../../../api-client.js';

test('batch upload reports transmitted bytes and waits for the server response', async () => {
  const previous = globalThis.XMLHttpRequest;
  const progress = [];
  class FakeRequest {
    constructor() { this.upload = {}; }
    open(method, path) { assert.equal(method, 'POST'); assert.equal(path, '/api/v1/images'); }
    setRequestHeader() {}
    send() {
      this.upload.onprogress({lengthComputable:true, loaded:50, total:100});
      this.upload.onprogress({lengthComputable:true, loaded:100, total:100});
      this.status = 201;
      this.responseText = JSON.stringify({accepted:[{id:'image'}]});
      this.onload();
    }
  }
  globalThis.XMLHttpRequest = FakeRequest;
  try {
    const result = await uploadWithProgress('/api/v1/images', {}, (loaded, total) => progress.push([loaded, total]));
    assert.deepEqual(progress, [[50,100],[100,100]]);
    assert.equal(result.accepted[0].id, 'image');
  } finally { globalThis.XMLHttpRequest = previous; }
});
