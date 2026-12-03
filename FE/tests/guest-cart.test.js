import assert from 'node:assert/strict'
import { beforeEach, test } from 'node:test'
import { addToCart, syncGuestCart } from '../src/cartService.js'
import { GUEST_CART_KEY, changeGuestQuantity, guestCartSnapshot, readGuestCart } from '../src/guestCart.js'

class MemoryStorage {
  values = new Map()
  getItem(key) { return this.values.get(key) ?? null }
  setItem(key, value) { this.values.set(key, String(value)) }
  removeItem(key) { this.values.delete(key) }
}

beforeEach(() => {
  globalThis.sessionStorage = new MemoryStorage()
  globalThis.window = new EventTarget()
})

test('guest add, edit and remove persist only IDs and quantities in session', async () => {
  await addToCart(null, 1, 2)
  await addToCart(null, 1, 3)
  assert.equal(readGuestCart().items[0].quantity, 5)
  assert.deepEqual(Object.keys(readGuestCart().items[0]).sort(), ['product_id', 'quantity'])
  changeGuestQuantity(1, 4)
  assert.equal(JSON.parse(guestCartSnapshot()).items[0].quantity, 4)
  changeGuestQuantity(1, null)
  assert.equal(sessionStorage.getItem(GUEST_CART_KEY), null)
})

test('merge keeps session until server confirms the matching transfer', async () => {
  changeGuestQuantity(1, 2, true)
  const original = readGuestCart().merge_id
  const result = await syncGuestCart({ id: 7 }, async (path, options) => {
    assert.equal(path, '/account/cart/merge')
    assert.equal(readGuestCart().merge_id, original)
    assert.equal(readGuestCart().pending_user_id, 7)
    assert.deepEqual(options.data.items, [{ product_id: 1, quantity: 2 }])
    return { merge_id: original, cart: { quantity: 2 }, skipped_product_ids: [] }
  })
  assert.equal(result.cart.quantity, 2)
  assert.equal(guestCartSnapshot(), '')
})

test('network failure preserves the batch and retry uses the same ID', async () => {
  changeGuestQuantity(1, 2, true)
  const original = readGuestCart().merge_id
  await assert.rejects(syncGuestCart({ id: 7 }, async () => { throw new Error('Network error') }), /Network/)
  assert.equal(readGuestCart().merge_id, original)
  assert.equal(readGuestCart().items[0].quantity, 2)
  assert.throws(() => changeGuestQuantity(1, 3), /chờ đồng bộ/)
  await syncGuestCart({ id: 7 }, async (path, options) => {
    assert.equal(options.data.merge_id, original)
    return { merge_id: original, cart: {}, skipped_product_ids: [] }
  })
  assert.equal(guestCartSnapshot(), '')
})

test('duplicate login callbacks share the same in-flight transfer', async () => {
  changeGuestQuantity(1, 1)
  let finish, calls = 0
  const request = (path, options) => {
    calls++
    return new Promise((resolve) => { finish = () => resolve({ merge_id: options.data.merge_id, cart: {}, skipped_product_ids: [] }) })
  }
  const first = syncGuestCart({ id: 7 }, request)
  const second = syncGuestCart({ id: 7 }, request)
  assert.equal(calls, 1)
  finish()
  await Promise.all([first, second])
  assert.equal(guestCartSnapshot(), '')
})

test('explicit validation failure permits adjusting the unmerged guest cart', async () => {
  changeGuestQuantity(1, 1)
  const error = new Error('Quantity overflow'); error.status = 400
  await assert.rejects(syncGuestCart({ id: 7 }, async () => { throw error }))
  assert.equal(readGuestCart().pending_user_id, undefined)
  changeGuestQuantity(1, 2)
  assert.equal(readGuestCart().items[0].quantity, 2)
})

test('unexpected acknowledgement cannot clear the guest cart', async () => {
  changeGuestQuantity(1, 1)
  await assert.rejects(syncGuestCart({ id: 7 }, async () => ({ merge_id: 'wrong', cart: {}, skipped_product_ids: [] })))
  assert.equal(readGuestCart().items.length, 1)
})

test('pending transfer cannot silently move to a different login account', async () => {
  changeGuestQuantity(1, 1)
  await assert.rejects(syncGuestCart({ id: 7 }, async () => { throw new Error('Network') }))
  assert.throws(() => syncGuestCart({ id: 8 }, async () => assert.fail('Must not call API')), /tài khoản đăng nhập trước/)
  assert.equal(readGuestCart().pending_user_id, 7)
})

test('empty guest cart never calls merge API; invalid quantity is rejected', async () => {
  await syncGuestCart({ id: 7 }, async () => assert.fail('Empty cart must not call server'))
  assert.throws(() => changeGuestQuantity(1, 0))
  changeGuestQuantity(1, 999)
  assert.throws(() => changeGuestQuantity(1, 1, true))
  assert.equal(readGuestCart().items[0].quantity, 999)
})
