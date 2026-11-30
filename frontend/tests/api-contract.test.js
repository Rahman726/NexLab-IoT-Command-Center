import test from 'node:test'
import assert from 'node:assert/strict'
import { apiRequest } from '../src/lib/api.js'

test('API client sends JSON payloads using the same relative API contract as Vite proxy', async () => {
  const previousFetch = globalThis.fetch
  let request
  globalThis.fetch = async (url, options) => {
    request = { url, options }
    return new Response(JSON.stringify({ id: 17, name: 'Contract sensor' }), {
      status: 201,
      headers: { 'content-type': 'application/json' },
    })
  }
  try {
    const created = await apiRequest('/devices', {
      method: 'POST', body: JSON.stringify({ name: 'Contract sensor', project_id: null }),
    })
    assert.equal(request.url, '/api/devices')
    assert.equal(request.options.method, 'POST')
    assert.equal(request.options.headers['Content-Type'], 'application/json')
    assert.deepEqual(created, { id: 17, name: 'Contract sensor' })
  } finally { globalThis.fetch = previousFetch }
})

test('API client reports backend validation errors without hiding the server message', async () => {
  const previousFetch = globalThis.fetch
  globalThis.fetch = async () => new Response(JSON.stringify({ detail: [{ msg: 'Field required' }] }), {
    status: 422,
    headers: { 'content-type': 'application/json' },
  })
  try {
    await assert.rejects(apiRequest('/devices', { method: 'POST', body: '{}' }), /Field required/)
  } finally { globalThis.fetch = previousFetch }
})
