import test from 'node:test'
import assert from 'node:assert/strict'
import { randomBytes } from 'node:crypto'
import jsQR from 'jsqr'
import { PNG } from 'pngjs'
import { generateUsageQr, usageLink } from '../src/usageQr.js'

function decode(image) {
  const png = PNG.sync.read(Buffer.from(image.split(',')[1], 'base64'))
  return jsQR(new Uint8ClampedArray(png.data), png.width, png.height)?.data
}

test('downloadable PNG decodes to the exact bracelet token link, without account query data', async () => {
  const token = randomBytes(32).toString('base64url')
  const base = 'https://bracelet.example/app/?account=synthetic#old'
  const result = await generateUsageQr(token, base)
  assert.ok(result.image.startsWith('data:image/png;base64,'))
  assert.equal(decode(result.image), `https://bracelet.example/app/#/v/${token}`)
  assert.equal(result.link, decode(result.image))
  const nextToken = randomBytes(32).toString('base64url')
  const next = await generateUsageQr(nextToken, base)
  assert.notEqual(decode(next.image), decode(result.image))
  assert.equal(decode(next.image), usageLink(nextToken, base))
})

test('invalid tokens and non-web links cannot generate a misleading QR', async () => {
  assert.throws(() => usageLink('', 'https://bracelet.example/'))
  await assert.rejects(generateUsageQr(randomBytes(32).toString('base64url'), 'javascript:alert(1)'))
})

test('QR uses the actual app host and path when a separate public URL is not configured', async () => {
  const originalWindow = globalThis.window
  globalThis.window = { location: { origin: 'https://bracelet.example', pathname: '/site/' } }
  try {
    const token = randomBytes(32).toString('base64url')
    const result = await generateUsageQr(token)
    assert.equal(decode(result.image), `https://bracelet.example/site/#/v/${token}`)
  } finally { globalThis.window = originalWindow }
})
