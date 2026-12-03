import { useState } from 'react'
import { addToCart } from '../cartService'
import useResource from '../hooks/useResource'
import { money } from '../format'
import { Loading, Notice } from '../components/UI'
import ProductPhoto from '../components/ProductPhoto'
import QuantityStepper from '../components/QuantityStepper'
import Icon from '../components/Icon'

export default function ProductDetail({ id, user, onCartChange }) {
  const { data, loading, error, reload } = useResource(`/products/${id}`)
  const [selected, setSelected] = useState(0)
  const [quantity, setQuantity] = useState(1)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [actionError, setActionError] = useState('')
  const images = data?.images?.length ? data.images : data?.image_url ? [{ id: 'cover', url: data.image_url }] : []
  const selectedIndex = Math.min(selected, Math.max(0, images.length - 1))
  const selectedPhoto = images[selectedIndex]?.url || ''
  const validQuantity = quantity !== '' && Number.isInteger(Number(quantity)) && Number(quantity) >= 1 && Number(quantity) <= 999

  async function add(event) {
    event.preventDefault()
    setBusy(true); setActionError(''); setMessage('')
    try {
      await addToCart(user, Number(id), Number(quantity))
      onCartChange()
      setMessage(`Đã thêm ${quantity} vòng vào ${user ? 'giỏ hàng' : 'giỏ hàng phiên'}.`)
    } catch (err) { setActionError(err.message) }
    finally { setBusy(false) }
  }

  return (
    <div className="store-container detail-page">
      <nav className="product-breadcrumb" aria-label="Đường dẫn sản phẩm">
        <a href="#/home">Trang chủ</a><span aria-hidden="true">/</span>
        <a href="#/home?section=products">Vòng tay</a>
        {data ? <><span aria-hidden="true">/</span><span aria-current="page">{data.name}</span></> : null}
      </nav>
      <Notice message={error} retry={reload} />
      {loading ? <Loading /> : data ? <>
        <div className="product-detail product-detail-refined">
          <section className="detail-gallery" aria-label={`Hình ảnh ${data.name}`}>
            <div className="detail-photo">
              <ProductPhoto key={selectedPhoto} src={selectedPhoto} name={data.name} loading="eager" />
            </div>
            {images.length > 1 ? <>
              <div className="gallery-controls">
                <span className="gallery-counter" aria-live="polite">Ảnh {selectedIndex + 1} / {images.length}</span>
                <div><button className="gallery-arrow previous" type="button" aria-label="Xem ảnh trước" disabled={selectedIndex === 0} onClick={() => setSelected(selectedIndex - 1)}><Icon name="arrow" size={18} /></button><button className="gallery-arrow" type="button" aria-label="Xem ảnh tiếp theo" disabled={selectedIndex === images.length - 1} onClick={() => setSelected(selectedIndex + 1)}><Icon name="arrow" size={18} /></button></div>
              </div>
              <div className="product-thumbnails" role="group" aria-label="Chọn ảnh sản phẩm">
                {images.map((image, index) => <button className={`image-choice ${selectedIndex === index ? 'selected' : ''}`} key={image.id} aria-label={`Xem ảnh ${index + 1} của ${data.name}`} aria-pressed={selectedIndex === index} onClick={() => setSelected(index)}><img src={image.url} alt="" width="76" height="70" loading="lazy" /></button>)}
              </div>
            </> : null}
          </section>

          <section className="product-detail-copy" aria-labelledby="product-title">
            <h1 id="product-title">{data.name}</h1>
            <strong className="detail-price">{money(data.price)}</strong>
            <dl className="detail-fees"><div><dt><Icon name="renewal" size={18} />Gia hạn hàng tháng</dt><dd>{money(data.renewal_price)}</dd></div></dl>

            <form className="product-purchase-form" onSubmit={add}>
              <div className="detail-quantity-row">
                <div className="detail-quantity-field"><label htmlFor="product-quantity">Số lượng</label><QuantityStepper id="product-quantity" value={quantity} onChange={setQuantity} disabled={busy} /></div>
                <div className="detail-subtotal"><span>Tạm tính</span><strong aria-live="polite">{validQuantity ? money(data.price * Number(quantity)) : '—'}</strong></div>
              </div>
              <button className="button detail-add-button" disabled={busy}><Icon name="cart" size={20} />{busy ? 'Đang thêm vào giỏ…' : 'Thêm vào giỏ hàng'}<Icon name="arrow" size={18} /></button>
            </form>

            <Notice message={actionError} />
            {message ? <div className="notice success" role="status"><Icon name="check" size={18} /><span>{message}</span><a href="#/cart" className="text-button">Xem giỏ</a></div> : null}
            <div className="purchase-guidance"><Icon name="tag" size={20} /><p>Ưu đãi theo số lượng được tính tự động trong giỏ hàng.</p></div>
            <p className="detail-session-note">{user ? 'Giỏ hàng được lưu trong tài khoản của bạn.' : 'Bạn có thể thêm vào giỏ trước, đăng nhập để lưu vào tài khoản sau.'}</p>
          </section>
        </div>

        <section className="product-description-section" aria-labelledby="product-description-title"><div><h2 id="product-description-title">Thông tin sản phẩm</h2><p>Tìm hiểu thêm về mẫu vòng bạn đang xem.</p></div><div className="product-full-description">{data.description || 'Thông tin sản phẩm đang được cập nhật.'}</div></section>
      </> : null}
    </div>
  )
}
