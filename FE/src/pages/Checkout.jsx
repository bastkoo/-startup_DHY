import { useRef, useState } from 'react'
import { api } from '../api'
import useResource from '../hooks/useResource'
import useGuestCart from '../hooks/useGuestCart'
import OrderItems from '../components/OrderItems'
import OrderSummary from '../components/OrderSummary'
import { Empty, Loading, Notice } from '../components/UI'
import Icon from '../components/Icon'

export default function Checkout({ user, onCartChange }) {
  const preview = useResource('/account/checkout', 0, { keepPreviousData: true })
  const addresses = useResource('/account/addresses')
  const guest = useGuestCart()
  const [addressId, setAddressId] = useState('')
  const [paymentMethod, setPaymentMethod] = useState('cod')
  const [busy, setBusy] = useState(false)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const request = useRef(null)
  const chosen = addressId ? addresses.data?.find((address) => String(address.id) === addressId) : addresses.data?.find((address) => address.is_default) || addresses.data?.[0]
  const cart = preview.data?.cart

  async function submit(event) {
    event.preventDefault()
    if (busy || guest.quantity || !chosen) return
    setError('')
    if (!request.current) {
      const values = Object.fromEntries(new FormData(event.currentTarget))
      request.current = { address_id: chosen.id, recipient_name: values.recipient_name, recipient_phone: values.recipient_phone,
        note: values.note, payment_method: values.payment_method, quote_id: preview.data.quote_id, request_id: crypto.randomUUID() }
    }
    setBusy(true); setPending(true)
    try {
      const order = await api('/account/orders', { method: 'POST', data: request.current })
      onCartChange()
      window.location.hash = `/order/${order.id}`
    } catch (err) {
      setError(err.message)
      if ([400, 404, 409].includes(err.status)) { request.current = null; setPending(false) }
    } finally { setBusy(false) }
  }

  const items = cart?.items.map((line) => ({ product_id: line.product.id, name: line.product.name, image_url: line.product.image_url, price: line.product.price, quantity: line.quantity, line_total: line.line_total })) || []
  return <div className="store-container customer-page checkout-page">
    <nav className="product-breadcrumb" aria-label="Các bước mua hàng"><a href="#/cart">Giỏ hàng</a><span aria-hidden="true">/</span><span aria-current="page">Xác nhận đặt hàng</span></nav>
    <div className="page-heading"><div><h1>Xác nhận đặt hàng</h1><p>Kiểm tra địa chỉ, sản phẩm và cách thanh toán trước khi đặt.</p></div><a className="text-button" href="#/my-orders">Đơn hàng của tôi<Icon name="arrow" size={17} /></a></div>
    <Notice message={preview.error} retry={preview.reload} /><Notice message={addresses.error} retry={addresses.reload} />
    {guest.quantity ? <Notice message="Giỏ hàng phiên chưa lưu xong. Hãy hoàn tất đồng bộ giỏ ở thông báo phía trên trước khi đặt hàng." /> : null}
    {(!preview.data && preview.loading) || addresses.loading ? <Loading /> : cart?.items.length ? <form onSubmit={submit}>
      <div className="order-layout">
        <div className="checkout-content"><fieldset className="checkout-fields" disabled={busy || pending}>
          <section className="panel checkout-section"><div className="checkout-section-heading"><h2><span>1</span>Địa chỉ nhận hàng</h2><a className="text-button" href="#/addresses?next=checkout">Thêm / sửa địa chỉ</a></div>
            {addresses.data?.length ? <div className="checkout-addresses">{addresses.data.map((address) => <label className={`checkout-address ${chosen?.id === address.id ? 'selected' : ''}`} key={address.id}><input type="radio" name="address_id" value={address.id} checked={chosen?.id === address.id} onChange={(e) => setAddressId(e.target.value)} required /><span><strong>{address.detail}</strong><span>{address.ward}, {address.province}</span>{address.is_default ? <small>Mặc định</small> : null}</span></label>)}</div> : <div className="checkout-no-address"><Icon name="pin" size={28} /><p>Bạn chưa có địa chỉ nhận hàng.</p><a className="button secondary" href="#/addresses?next=checkout">Thêm địa chỉ nhận hàng</a></div>}
            <div className="form-grid recipient-fields"><label>Họ tên người nhận<input name="recipient_name" defaultValue={user.name} maxLength={255} required autoComplete="name" /></label><label>Số điện thoại nhận hàng<input name="recipient_phone" type="tel" inputMode="tel" defaultValue={user.phone} maxLength={20} required autoComplete="tel" /></label></div>
          </section>
          <section className="panel checkout-section"><div className="checkout-section-heading"><h2><span>2</span>Ghi chú đơn hàng</h2></div><label className="sr-only" htmlFor="order-note">Ghi chú cho đơn hàng</label><textarea id="order-note" name="note" rows="3" maxLength={2000} placeholder="Lưu ý khi nhận hàng, thời gian liên hệ…" /><p className="form-help">Không bắt buộc, tối đa 2.000 ký tự.</p></section>
          <section className="panel checkout-section"><div className="checkout-section-heading"><h2><span>3</span>Sản phẩm đã chọn</h2><span className="muted">{cart.quantity} vòng</span></div><OrderItems items={items} /></section>
          <section className="panel checkout-section"><div className="checkout-section-heading"><h2><span>4</span>Phương thức thanh toán</h2></div>
            <label className={`checkout-payment ${paymentMethod === 'cod' ? 'selected' : ''}`}><input type="radio" name="payment_method" value="cod" checked={paymentMethod === 'cod'} onChange={() => setPaymentMethod('cod')} /><span><strong>Thanh toán khi nhận hàng</strong><small>Thanh toán tiền hàng khi nhận được đơn.</small></span><Icon name="money" size={24} /></label>
            <label className={`checkout-payment ${paymentMethod === 'qr' ? 'selected' : ''} ${!preview.data.sepay?.enabled || cart.total <= 0 ? 'unavailable' : ''}`}><input type="radio" name="payment_method" value="qr" checked={paymentMethod === 'qr'} onChange={() => setPaymentMethod('qr')} disabled={!preview.data.sepay?.enabled || cart.total <= 0} /><span><strong>Thanh toán QR qua SePay</strong><small>{preview.data.sepay?.enabled ? `${preview.data.sepay.environment === 'sandbox' ? 'Sandbox · Thử nghiệm, không thu tiền thật. ' : ''}Thanh toán sau khi quản lý chốt phí giao hàng.` : 'Thanh toán SePay hiện chưa khả dụng.'}</small></span><Icon name="qr" size={24} /></label>
          </section>
        </fieldset></div>
        <OrderSummary data={{ ...cart, shipping_fee: null }}><Notice message={error} />
          {pending && !busy ? <p className="order-submit-note" role="status">Chưa xác nhận được kết quả đặt hàng. Bấm thử lại để kiểm tra cùng đơn này.</p> : null}
          <button className="button checkout-submit" disabled={busy || preview.loading || !chosen || Boolean(guest.quantity)}><Icon name="orders" size={19} />{busy ? 'Đang đặt hàng…' : pending ? 'Thử lại đặt hàng' : 'Xác nhận đặt hàng'}</button>
          {error && !pending ? <button type="button" className="text-button" disabled={preview.loading} onClick={preview.reload}>Tải lại sản phẩm và tổng tiền</button> : null}
          <p className="order-submit-note">{paymentMethod === 'qr' ? 'Sau khi quản lý xác nhận phí giao hàng, mở chi tiết đơn để thanh toán qua SePay.' : 'Thanh toán khi nhận hàng.'} Bạn có thể hủy khi đơn chưa bắt đầu giao và chưa thanh toán.</p>
        </OrderSummary>
      </div>
    </form> : !preview.error ? <section className="panel"><Empty title="Giỏ hàng đang trống" action={<a className="button" href="#/home?section=products">Chọn vòng tay</a>}>Nếu bạn vừa đặt hàng, hãy xem trong <a className="text-button" href="#/my-orders">Đơn hàng của tôi</a>.</Empty></section> : null}
  </div>
}
