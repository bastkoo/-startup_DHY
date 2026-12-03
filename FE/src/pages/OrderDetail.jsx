import { useEffect, useState } from 'react'
import { api } from '../api'
import useResource from '../hooks/useResource'
import { Confirm, Loading, Notice } from '../components/UI'
import OrderItems from '../components/OrderItems'
import OrderSummary from '../components/OrderSummary'
import OrderTimeline from '../components/OrderTimeline'
import OrderAdminActions from '../components/OrderAdminActions'
import Icon from '../components/Icon'
import { dateTime } from '../format'
import { listHref } from '../transactionLinks'
import OrderUsageQrs from '../components/OrderUsageQrs'
import SePayPayment from '../components/SePayPayment'

export default function OrderDetail({ id, admin = false, listQuery = '' }) {
  const resource = useResource(`/${admin ? 'admin' : 'account'}/orders/${id}`, 0, { keepPreviousData: true })
  const order = resource.data
  const [confirmCancel, setConfirmCancel] = useState(false)
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState('')
  const [message, setMessage] = useState('')
  const { reload } = resource
  useEffect(() => { window.scrollTo({ top: 0, behavior: 'instant' }) }, [id])
  useEffect(() => {
    if (!order || order.status >= 3) return
    const timer = window.setInterval(() => { if (!document.hidden) reload() }, 30000)
    return () => window.clearInterval(timer)
  }, [order, reload])

  async function cancel() {
    setBusy(true); setActionError('')
    try { await api(`/account/orders/${id}/cancel`, { method: 'POST' }); setConfirmCancel(false); setMessage('Đã hủy đơn hàng.'); reload() }
    catch (err) { setActionError(err.message) }
    finally { setBusy(false) }
  }

  async function copyCode() {
    try { await navigator.clipboard.writeText(String(id)); setMessage('Đã sao chép mã đơn hàng.') }
    catch { setMessage(`Mã đơn hàng: ${id}. Bạn có thể chọn và sao chép mã này.`) }
  }

  const content = <>
    <nav className="product-breadcrumb" aria-label="Đường dẫn đơn hàng"><a href={listHref(admin ? 'orders' : 'my-orders', listQuery)}>{admin ? 'Xử lý đơn hàng' : 'Đơn hàng của tôi'}</a><span aria-hidden="true">/</span><span aria-current="page">Chi tiết đơn #{id}</span></nav>
    <Notice message={resource.error} retry={reload} />{message ? <div className="notice success" role="status"><Icon name="check" size={18} /><span>{message}</span></div> : null}
    {!order && resource.loading ? <Loading /> : order ? <div className="order-layout">
      <div className="order-detail-main">{admin ? <OrderAdminActions key={`${order.id}-${order.status}-${order.paid}`} order={order} onSaved={() => { setMessage('Đã cập nhật đơn hàng.'); reload() }} /> : null}{order.status === 3 ? <OrderUsageQrs usages={order.usages} /> : null}<section className="panel order-overview">
        <div className="order-heading"><div><h1>Đơn hàng #{order.id}</h1><p>Đặt lúc {dateTime(order.created_at)}</p></div><span className={`order-status order-status-${order.status}`}>{order.status_label}</span>
          <div className="order-heading-actions"><span><Icon name="truck" size={18} />Giao hàng tận nơi</span><button className="text-button" onClick={copyCode}><Icon name="copy" size={16} />Sao chép mã đơn</button>{!admin && order.can_cancel ? <button className="button secondary" disabled={busy} onClick={() => { setActionError(''); setConfirmCancel(true) }}>Hủy đơn hàng</button> : null}<button className="icon-button" aria-label="Làm mới trạng thái đơn hàng" title="Làm mới trạng thái" disabled={resource.loading} onClick={reload}><Icon name="renewal" size={18} /></button></div>
        </div>
        <OrderTimeline key={`${order.status}`} tracking={order.tracking} status={order.status} />
        <div className="order-recipient-grid"><section><h2>Thông tin người nhận</h2><strong>{order.recipient_name || 'Đơn cũ chưa lưu tên người nhận'}</strong><p>{order.recipient_phone || 'Chưa có số điện thoại nhận hàng'}</p></section><section><h2>Nhận hàng tại</h2><p>{order.address || 'Đơn cũ chưa lưu địa chỉ nhận hàng'}</p></section><section><h2>Ghi chú đơn hàng</h2><p className="preserve-lines">{order.note || 'Không có ghi chú.'}</p></section></div>
        {order.cancelled_at ? <p className="order-cancelled-note">Đã hủy lúc {dateTime(order.cancelled_at)}.</p> : null}
      </section>
      <section className="order-products-section"><div className="order-products-heading"><h2>Danh sách sản phẩm</h2><span>{order.items.length} mẫu · {order.item_count} vòng</span></div><div className="panel"><OrderItems items={order.items} /></div></section>
      </div>
      <OrderSummary data={order} showPayment>{!admin && order.payment_method === 'sepay' ? <SePayPayment key={`${order.total}-${order.shipping_fee}-${order.paid}-${order.status}`} kind="order" id={id} total={order.total} onUpdated={reload} /> : admin && order.payment_method === 'sepay' ? <a className="button secondary" href={`#/sepay-payments?q=${order.id}`}>Đối chiếu SePay</a> : null}</OrderSummary>
    </div> : null}
    {confirmCancel ? <Confirm title="Hủy đơn hàng?" busy={busy} error={actionError} onClose={() => setConfirmCancel(false)} onConfirm={cancel}>Đơn #{id} sẽ được hủy. Giỏ hàng không tự khôi phục; bạn có thể chọn lại sản phẩm nếu muốn đặt đơn mới.</Confirm> : null}
  </>
  return admin ? content : <div className="store-container customer-page order-detail-page">{content}</div>
}
