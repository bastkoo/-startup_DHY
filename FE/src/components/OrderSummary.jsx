import { money } from '../format'
import Icon from './Icon'

export default function OrderSummary({ data, children, showPayment = false }) {
  const shippingPending = data.shipping_fee === null || data.shipping_fee === undefined
  const legacy = data.has_checkout_snapshot === false
  return <aside className="order-summary panel"><h2>Thông tin thanh toán</h2>
    {data.payment_method === 'sepay' && (data.sepay?.payment?.environment || data.sepay?.environment) === 'sandbox' ? <p className="sepay-sandbox">Sandbox · Đơn thử nghiệm, không phải tiền thật.</p> : null}
    <dl className="order-totals"><div><dt>Tổng tiền hàng</dt><dd>{money(data.subtotal)}</dd></div><div><dt>Giảm giá{data.discount_percent ? ` (${data.discount_percent}%)` : ''}</dt><dd>−{money(data.discount_amount)}</dd></div><div><dt>Phí giao hàng</dt><dd>{shippingPending ? 'Chưa xác nhận' : money(data.shipping_fee)}</dd></div></dl>
    {data.promotion_name || data.promotion?.name ? <p className="order-applied-discount"><Icon name="tag" size={16} />{data.promotion_name || data.promotion.name}</p> : null}
    <div className="order-total-final"><span>{legacy ? 'Tổng tiền đã lưu' : shippingPending ? 'Tạm thanh toán' : 'Tổng thanh toán'}</span><strong>{money(data.total)}</strong></div>
    {shippingPending ? <p className="order-fee-note">{legacy ? 'Đơn cũ chưa có dữ liệu chi tiết phí giao hàng.' : 'Chưa bao gồm phí giao hàng. Phí giao hàng sẽ được xác nhận khi xử lý đơn.'}</p> : null}
    {showPayment ? <div className="order-payment-info"><h3>Phương thức thanh toán</h3><p>{data.payment_label}</p><span className={`order-payment-state ${data.paid ? 'is-paid' : ''}`}><Icon name={data.paid ? 'check' : 'info'} size={17} />{data.paid ? 'Đã thanh toán' : 'Chưa thanh toán'}</span>{!data.paid && data.payment_method === 'cod' ? <p className="form-help">Thanh toán khi nhận hàng. Hệ thống chỉ ghi nhận đã thanh toán khi được xác nhận thu tiền.</p> : null}</div> : null}
    {children}
  </aside>
}
