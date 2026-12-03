import { useState } from 'react'
import useResource from '../hooks/useResource'
import useGuestCart from '../hooks/useGuestCart'
import useGuestQuote from '../hooks/useGuestQuote'
import { changeGuestQuantity } from '../guestCart'
import { api } from '../api'
import { money } from '../format'
import { Empty, Loading, Notice } from '../components/UI'
import ProductPhoto from '../components/ProductPhoto'
import Icon from '../components/Icon'
import QuantityStepper from '../components/QuantityStepper'

function Quantity({ value, disabled, onSave, productName }) {
  const [quantity, setQuantity] = useState(value)
  return <form className="quantity-form" onSubmit={(e) => { e.preventDefault(); onSave(Number(quantity)) }}><QuantityStepper value={quantity} disabled={disabled} onChange={setQuantity} onCommit={onSave} label={`Số lượng ${productName}`} /><button className="text-button" disabled={disabled || Number(quantity) === value}>Cập nhật</button></form>
}

export default function Cart({ user, onCartChange, cartVersion }) {
  const guest = useGuestCart()
  const account = useResource(user ? '/account/cart' : null, cartVersion)
  const quote = useGuestQuote(guest.cart, !user)
  const { data, loading, reload } = user ? account : quote
  const error = user ? account.error : guest.error || quote.error
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState('')
  const guestPending = !user && Boolean(guest.cart.pending_user_id)

  async function change(product, quantity) {
    setBusy(true); setActionError('')
    try {
      if (user) {
        await api(`/account/cart/items/${product.id}`, { method: quantity === null ? 'DELETE' : 'PUT', ...(quantity === null ? {} : { data: { quantity } }) })
      } else {
        changeGuestQuantity(product.id, quantity)
      }
      onCartChange()
    } catch (err) { setActionError(err.message) }
    finally { setBusy(false) }
  }

  return (
    <div className="store-container customer-page">
      <div className="page-heading">
        <div><h1>Giỏ hàng của bạn</h1><p>{user ? 'Giỏ hàng được lưu trong tài khoản để bạn tiếp tục bất cứ lúc nào.' : 'Giỏ tạm được giữ trong phiên trình duyệt này. Đăng nhập để lưu vào tài khoản.'}</p></div>
        <a className="text-button" href="#/home?section=products">Tiếp tục xem vòng<Icon name="arrow" size={18} /></a>
      </div>
      <Notice message={error} retry={reload} /><Notice message={actionError} />
      {guestPending ? <div className="notice error" role="alert">Giỏ tạm đang chờ xác nhận lưu. Hãy đăng nhập lại tài khoản vừa dùng để hoàn tất; giỏ tạm vẫn được giữ nguyên.</div> : null}
      {loading ? <Loading /> : data?.items.length ? (
        <div className="cart-layout">
          <div className="cart-lines">
            {data.items.map((line) => (
              <article className="cart-line" key={line.product.id}>
                <a className="cart-photo" href={line.unavailable ? '#/home?section=products' : `#/product/${line.product.id}`}><ProductPhoto key={line.product.image_url} src={line.product.image_url} name={line.product.name} /></a>
                <div className="cart-line-copy">
                  <a href={line.unavailable ? '#/home?section=products' : `#/product/${line.product.id}`}><h2>{line.product.name}</h2></a>
                  <p>{line.unavailable ? 'Không còn bán. Bạn có thể gỡ mẫu vòng này khỏi giỏ.' : `${money(line.product.price)} / vòng`}</p>
                  {!line.unavailable ? <Quantity key={`${line.product.id}-${line.quantity}`} value={line.quantity} productName={line.product.name} disabled={busy || guestPending} onSave={(amount) => change(line.product, amount)} /> : <p>Số lượng: {line.quantity}</p>}
                </div>
                <div className="cart-line-total"><strong>{line.unavailable ? '—' : money(line.line_total)}</strong><button className="text-button danger-text" disabled={busy || guestPending} onClick={() => change(line.product, null)}>Gỡ khỏi giỏ</button></div>
              </article>
            ))}
          </div>
          <aside className="cart-summary">
            <h2>Tóm tắt giỏ hàng</h2>
            <dl><div><dt>Số lượng</dt><dd>{data.quantity} vòng</dd></div><div><dt>Tạm tính</dt><dd>{money(data.subtotal)}</dd></div><div><dt>Giảm giá {data.discount_percent ? `(${data.discount_percent}%)` : ''}</dt><dd>−{money(data.discount_amount)}</dd></div></dl>
            {data.promotion ? <p className="applied-promotion"><Icon name="tag" size={17} />{data.promotion.name}</p> : <p className="form-help">Chưa có ưu đãi phù hợp với số lượng hiện tại.</p>}
            <div className="cart-grand-total"><span>Tổng dự kiến</span><strong>{money(data.total)}</strong></div>
            {data.unavailable_product_ids?.length ? <p className="form-help">Tổng dự kiến chỉ tính các mẫu vòng còn trong danh mục.</p> : null}
            <p className="form-help">Áp dụng một mức giảm cao nhất đang hiệu lực, theo tổng số vòng. Giá được tính lại từ hệ thống mỗi lần cập nhật.</p>
            <a className="button guest-cart-login" href={user ? '#/checkout' : '#/login?next=checkout'} aria-disabled={Boolean(data.unavailable_product_ids?.length || guestPending || busy || loading)} onClick={(event) => { if (data.unavailable_product_ids?.length || guestPending || busy || loading) event.preventDefault() }}>Mua ngay<Icon name="arrow" size={18} /></a>
            <p className="checkout-note">{data.unavailable_product_ids?.length ? 'Gỡ các mẫu vòng không còn trong danh mục trước khi đặt hàng.' : user ? 'Kiểm tra địa chỉ nhận hàng và phương thức thanh toán ở bước tiếp theo.' : 'Đăng nhập để lưu giỏ và tiếp tục chọn địa chỉ nhận hàng.'}</p>
          </aside>
        </div>
      ) : !error ? <section className="panel"><Empty title="Giỏ hàng đang trống" action={<a className="button" href="#/home?section=products">Chọn vòng tay</a>}>Khám phá các mẫu vòng và thêm sản phẩm bạn muốn lưu.</Empty></section> : null}
    </div>
  )
}
