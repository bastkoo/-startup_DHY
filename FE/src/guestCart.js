export const GUEST_CART_KEY = 'safety-guest-cart-v1'
export const GUEST_CART_EVENT = 'guest-cart-changed'

export function guestCartSnapshot() {
  return sessionStorage.getItem(GUEST_CART_KEY) || ''
}

export function readGuestCart(raw = guestCartSnapshot()) {
  if (!raw) return { items: [], merge_id: null }
  try {
    const cart = JSON.parse(raw)
    if (cart.version !== 1 || typeof cart.merge_id !== 'string' || !Array.isArray(cart.items) || cart.items.length > 100) throw new Error()
    const ids = new Set()
    for (const item of cart.items) {
      if (!Number.isSafeInteger(item.product_id) || item.product_id < 1 || !Number.isInteger(item.quantity) || item.quantity < 1 || item.quantity > 999 || ids.has(item.product_id)) throw new Error()
      ids.add(item.product_id)
    }
    return cart
  } catch {
    throw new Error('Giỏ hàng phiên không hợp lệ. Vui lòng kiểm tra dữ liệu trình duyệt.')
  }
}

function save(cart) {
  try {
    if (cart.items.length) sessionStorage.setItem(GUEST_CART_KEY, JSON.stringify(cart))
    else sessionStorage.removeItem(GUEST_CART_KEY)
  } catch {
    throw new Error('Không lưu được giỏ hàng phiên. Vui lòng cho phép lưu trữ trong trình duyệt và thử lại.')
  }
  window.dispatchEvent(new Event(GUEST_CART_EVENT))
  return cart
}

export function changeGuestQuantity(productId, quantity, add = false) {
  if (!Number.isSafeInteger(productId) || productId < 1 || (quantity !== null && (!Number.isInteger(quantity) || quantity < 1 || quantity > 999))) throw new Error('Số lượng phải là số nguyên từ 1 đến 999.')
  const cart = readGuestCart()
  if (cart.pending_user_id) throw new Error('Giỏ hàng đang chờ đồng bộ. Vui lòng đăng nhập lại tài khoản vừa dùng để hoàn tất trước khi chỉnh sửa.')
  const previous = cart.items.find((item) => item.product_id === productId)
  const amount = quantity === null ? null : quantity + (add ? previous?.quantity || 0 : 0)
  if (amount > 999) throw new Error('Mỗi mẫu vòng có tối đa 999 sản phẩm trong giỏ.')
  const items = cart.items.filter((item) => item.product_id !== productId)
  if (amount !== null) items.push({ product_id: productId, quantity: amount })
  if (items.length > 100) throw new Error('Giỏ hàng có tối đa 100 mẫu vòng.')
  return save({ version: 1, merge_id: crypto.randomUUID(), items })
}

export function markGuestCartPending(userId) {
  const cart = readGuestCart()
  if (!cart.items.length) return cart
  if (cart.pending_user_id && cart.pending_user_id !== userId) throw new Error('Giỏ hàng phiên đang chờ lưu vào tài khoản đăng nhập trước. Hãy đăng nhập lại tài khoản đó để hoàn tất.')
  return save({ ...cart, pending_user_id: userId })
}

export function releaseGuestCartPending(mergeId) {
  const cart = readGuestCart()
  if (cart.merge_id === mergeId) { const remaining = { ...cart }; delete remaining.pending_user_id; return save(remaining) }
}

export function clearMergedGuestCart(mergeId) {
  if (readGuestCart().merge_id !== mergeId) return false
  sessionStorage.removeItem(GUEST_CART_KEY)
  window.dispatchEvent(new Event(GUEST_CART_EVENT))
  return true
}
