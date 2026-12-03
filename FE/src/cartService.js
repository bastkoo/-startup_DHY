import { api } from './api.js'
import { changeGuestQuantity, clearMergedGuestCart, markGuestCartPending, readGuestCart, releaseGuestCartPending } from './guestCart.js'

let pendingMerge = null

export async function addToCart(user, productId, quantity = 1) {
  if (!user) return changeGuestQuantity(productId, quantity, true)
  await syncGuestCart(user)
  return api('/account/cart/items', { method: 'POST', data: { product_id: productId, quantity } })
}

export function syncGuestCart(user, request = api) {
  const initial = readGuestCart()
  if (!initial.items.length) return Promise.resolve(null)
  const key = `${user.id}:${initial.merge_id}`
  if (pendingMerge?.key === key) return pendingMerge.promise
  const cart = markGuestCartPending(user.id)
  const promise = request('/account/cart/merge', { method: 'POST', data: { merge_id: cart.merge_id, items: cart.items } })
    .then((result) => {
      if (result.merge_id !== cart.merge_id || !result.cart || !Array.isArray(result.skipped_product_ids)) throw new Error('Chưa xác nhận được giỏ hàng đã lưu. Vui lòng thử đồng bộ lại.')
      clearMergedGuestCart(cart.merge_id)
      return result
    })
    .catch((error) => {
      // Explicit validation failures rolled back at the server. Unknown failures
      // keep the same immutable batch so retries cannot add items twice.
      if ([400, 404, 409].includes(error.status)) releaseGuestCartPending(cart.merge_id)
      throw error
    })
    .finally(() => { if (pendingMerge?.key === key) pendingMerge = null })
  pendingMerge = { key, promise }
  return promise
}
