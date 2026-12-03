import test from 'node:test'
import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { api } from '../src/api.js'

test('public lookup keeps the token out of URLs and never sends account credentials', async () => {
  const originalFetch = globalThis.fetch
  const originalStorage = globalThis.sessionStorage
  const token = randomUUID()
  let request
  globalThis.sessionStorage = { getItem() { throw new Error('Public lookup must not read account credentials') } }
  globalThis.fetch = async (url, options) => {
    request = { url, options }
    return { ok: true, status: 200, json: async () => ({ wearer_name: 'Synthetic' }) }
  }
  try {
    await api('/public/bracelets/lookup', { method: 'POST', data: { token }, anonymous: true })
    assert.equal(request.url, '/api/v1/public/bracelets/lookup')
    assert.equal(request.options.headers.Authorization, undefined)
    assert.equal(request.options.credentials, 'omit')
    assert.equal(request.options.referrerPolicy, 'no-referrer')
    assert.equal(request.options.cache, 'no-store')
    assert.deepEqual(JSON.parse(request.options.body), { token })
  } finally {
    globalThis.fetch = originalFetch
    globalThis.sessionStorage = originalStorage
  }
})
