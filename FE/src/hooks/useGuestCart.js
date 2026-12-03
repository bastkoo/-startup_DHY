import { useSyncExternalStore } from 'react'
import { GUEST_CART_EVENT, GUEST_CART_KEY, guestCartSnapshot, readGuestCart } from '../guestCart'

function subscribe(listener) {
  const onStorage = (event) => { if (event.key === GUEST_CART_KEY) listener() }
  window.addEventListener(GUEST_CART_EVENT, listener)
  window.addEventListener('storage', onStorage)
  return () => { window.removeEventListener(GUEST_CART_EVENT, listener); window.removeEventListener('storage', onStorage) }
}

export default function useGuestCart() {
  const snapshot = useSyncExternalStore(subscribe, guestCartSnapshot, () => '')
  try {
    const cart = readGuestCart(snapshot)
    return { cart, quantity: cart.items.reduce((sum, row) => sum + row.quantity, 0), error: '' }
  } catch (error) {
    return { cart: { items: [] }, quantity: 0, error: error.message }
  }
}
