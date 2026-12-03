import { useEffect, useState } from 'react'
import { api } from '../api'

const EMPTY_CART = { items: [], quantity: 0, subtotal: 0, total: 0, discount_percent: 0, discount_amount: 0, promotion: null, unavailable_product_ids: [] }

export default function useGuestQuote(cart, enabled) {
  const [state, setState] = useState({ data: null, error: '', key: '' })
  const [retry, setRetry] = useState(0)
  const itemsJSON = JSON.stringify(cart.items)
  const key = JSON.stringify([itemsJSON, retry])
  const empty = cart.items.length === 0
  useEffect(() => {
    if (!enabled || empty) return
    const controller = new AbortController()
    api('/cart/quote', { method: 'POST', data: { items: JSON.parse(itemsJSON) }, signal: controller.signal })
      .then((data) => { if (!controller.signal.aborted) setState({ data, error: '', key }) })
      .catch((error) => { if (!controller.signal.aborted) setState({ data: null, error: error.message, key }) })
    return () => controller.abort()
  }, [enabled, empty, itemsJSON, key])
  const current = empty ? { data: EMPTY_CART, error: '', loading: false } : state.key === key ? { ...state, loading: false } : { data: null, error: '', loading: true }
  return { ...current, reload: () => setRetry((value) => value + 1) }
}
