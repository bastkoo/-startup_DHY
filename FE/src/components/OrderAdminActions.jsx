import { useState } from 'react'
import { api } from '../api'
import { Confirm, Notice } from './UI'
import { money } from '../format'

export default function OrderAdminActions({ order, onSaved }) {
  const [next, setNext] = useState(String(order.allowed_statuses[0]?.value ?? ''))
  const [pending, setPending] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const canMarkPaid = order.status === 3 && !order.paid && order.payment_method === 'cod'
  if (!order.allowed_statuses.length && !canMarkPaid) return null

  function prepare(event) {
    event.preventDefault()
    const values = Object.fromEntries(new FormData(event.currentTarget))
    const payload = { status: Number(next), paid: values.paid === 'on' }
    if (values.shipping_fee !== undefined && values.shipping_fee !== '') payload.shipping_fee = Number(values.shipping_fee)
    setError(''); setPending(payload)
  }

  async function save() {
    setBusy(true); setError('')
    try { await api(`/admin/orders/${order.id}/status`, { method: 'PATCH', data: pending }); setPending(null); onSaved() }
    catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  return <section className="panel order-admin-actions"><h2>Cập nhật đơn #{order.id}</h2><p className="order-action-context">{order.recipient_name || 'Chưa có tên người nhận'} · {money(order.total)} · {order.status_label}</p>
    {order.payment_method === 'sepay' && (order.sepay?.payment?.environment || order.sepay?.environment) === 'sandbox' ? <p className="sepay-sandbox">Đơn Sandbox · Chỉ thử nghiệm. Kiểm tra trước khi giao hàng thật.</p> : null}
    {order.allowed_statuses.length ? <form onSubmit={prepare}><div className="form-grid"><label>Trạng thái tiếp theo<select value={next} onChange={(e) => setNext(e.target.value)} required>{order.allowed_statuses.map((status) => <option value={status.value} key={status.value}>{status.label}</option>)}</select></label>
      {order.status < 2 && next !== '4' ? <label>Phí giao hàng (đ)<input name="shipping_fee" type="number" min="0" max="1000000000" step="1" required={(next === '2' || order.payment_method === 'sepay') && order.shipping_fee === null} disabled={Boolean(order.sepay?.payment)} defaultValue={order.shipping_fee ?? ''} placeholder="Nhập 0 nếu miễn phí…" /><small>{order.sepay?.payment ? 'Phí đã chốt theo yêu cầu thanh toán SePay.' : 'Xác nhận phí để người mua thanh toán và trước khi giao hàng.'}</small></label> : null}
      {next === '3' && order.payment_method === 'cod' ? <label className="checkbox-label full"><input type="checkbox" name="paid" />Tôi xác nhận đã thu tiền COD của đơn hàng này</label> : null}
      </div>{next === '3' ? <p>Giao thành công sẽ cấp {order.item_count} vòng cho tài khoản người mua. Hạn sử dụng bắt đầu khi cập nhật thành công và kéo dài 2 tháng.</p> : null}<div className="form-actions"><button className="button" disabled={busy}>Cập nhật trạng thái</button></div></form> : <button className="button" onClick={() => { setError(''); setPending({ status: 3, paid: true }) }}>Xác nhận đã thu tiền COD</button>}
    {pending ? <Confirm title="Xác nhận cập nhật đơn hàng?" busy={busy} error={error} onClose={() => setPending(null)} onConfirm={save} danger={pending.status === 4}>Đơn #{order.id} sẽ được cập nhật sang {pending.status === 3 && order.status === 3 ? 'đã thu tiền COD' : order.allowed_statuses.find((status) => status.value === pending.status)?.label}.{pending.shipping_fee !== undefined ? ` Phí giao hàng: ${money(pending.shipping_fee)}.` : ''}{pending.paid ? ' Bạn xác nhận đã nhận tiền thanh toán.' : ''}</Confirm> : null}
    {!pending ? <Notice message={error} /> : null}
  </section>
}
