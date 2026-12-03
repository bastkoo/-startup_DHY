import { useEffect, useState } from 'react'
import useResource from '../hooks/useResource'
import { addToCart } from '../cartService'
import Icon from '../components/Icon'
import { Empty, Loading, Notice, Pagination } from '../components/UI'
import logo from '../assets/logo.png'
import ProductPhoto from '../components/ProductPhoto'
import ProductCard from '../components/ProductCard'
import PromotionBanner from '../components/PromotionBanner'

export default function StoreHome({ user, onCartChange, query }) {
  const params = new URLSearchParams(query)
  const page = Number(params.get('page')) || 1
  const search = params.get('q') || ''
  const section = params.get('section')
  const { data, loading, error, reload } = useResource(`/products?${new URLSearchParams({ page, q: search })}`)
  const { data: promotions } = useResource('/promotions')
  const [busy, setBusy] = useState(null)
  const [actionError, setActionError] = useState('')
  const [notice, setNotice] = useState('')
  useEffect(() => { if (section === 'products') document.getElementById('products')?.scrollIntoView() }, [section, query])
  async function add(product) {
    setBusy(product.id); setActionError(''); setNotice('')
    try { await addToCart(user, product.id); onCartChange(); setNotice(`Đã thêm ${product.name} vào giỏ hàng${user ? '' : ' phiên'}.`) }
    catch (err) { setActionError(err.message) }
    finally { setBusy(null) }
  }
  function filter(event) {
    event.preventDefault()
    const q = new FormData(event.currentTarget).get('q')
    window.location.hash = `/home?${new URLSearchParams({ q, section: 'products' })}`
  }
  const heroProduct = data?.items.find((item) => item.image_url)
  return <><section className="welcome-banner"><div className="welcome-content"><h1>An tâm bên bạn,<br />trong từng kết nối.</h1><p>{user ? `Chào ${user.name}, cùng chăm sóc những người bạn yêu thương.` : 'Chào mừng bạn đến với Safety within reach.'} Vòng tay NFC & QR giúp thông tin cần thiết luôn ở trong tầm tay.</p><a className="button" href="#/home?section=products">Khám phá vòng tay<Icon name="arrow" size={18} /></a><div className="banner-detail"><Icon name="bracelet" size={20} /><span>Một chiếc vòng. Thêm một kết nối an tâm.</span></div></div><div className="welcome-image">{heroProduct ? <ProductPhoto key={heroProduct.image_url} src={heroProduct.image_url} name={heroProduct.name} /> : <img src={logo} width="540" height="360" alt="Safety within reach" />}</div></section>
    <div className="store-container"><section id="products" className="store-products"><div className="store-section-heading"><div><h2>Chọn vòng cho người bạn thương</h2><p>Chọn mẫu vòng phù hợp và xem đầy đủ thông tin trong trang chi tiết.</p></div><form className="catalog-search" onSubmit={filter}><label className="sr-only" htmlFor="catalog-search">Tìm mẫu vòng</label><input id="catalog-search" name="q" type="search" placeholder="Tìm mẫu vòng…" defaultValue={search} key={search} /><button className="icon-button" aria-label="Tìm kiếm"><Icon name="search" /></button></form></div>
      <PromotionBanner programs={promotions} />
      <Notice message={error} retry={reload} /><Notice message={actionError} />{notice ? <div className="notice success" role="status"><Icon name="check" /><span>{notice}</span><a className="text-button" href="#/cart">Xem giỏ hàng</a></div> : null}
      {loading ? <Loading /> : data?.items.length ? <><div className="product-grid">{data.items.map((product) => <ProductCard key={product.id} product={product} busy={busy} onAdd={add} />)}</div><Pagination data={data} onChange={(next) => { window.location.hash = `/home?${new URLSearchParams({ page: next, q: search, section: 'products' })}` }} /></> : !error ? <Empty title={search ? 'Chưa tìm thấy mẫu vòng phù hợp' : 'Danh mục đang được cập nhật'}>{search ? 'Thử từ khóa khác để tìm mẫu vòng của bạn.' : 'Các mẫu vòng sẽ hiển thị tại đây khi được thêm vào hệ thống.'}</Empty> : null}
    </section><section className="care-note"><Icon name="info" size={26} /><div><h2>Thông tin riêng cho từng người đeo</h2><p>Trong tài khoản, bạn có thể cập nhật liên hệ khẩn cấp, tiền sử bệnh và thông tin sức khỏe cho từng vòng đã được cấp.</p></div><a className="text-button" href={user ? '#/my-bracelets' : '#/login?next=my-bracelets'}>Đến vòng của tôi<Icon name="arrow" size={18} /></a></section></div>
  </>
}
