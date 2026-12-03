import { useEffect, useRef } from 'react'
import logo from '../assets/logo.png'
import Icon from './Icon'
import useResource from '../hooks/useResource'
import StoreFooter from './StoreFooter'
import useGuestCart from '../hooks/useGuestCart'

export default function StoreLayout({ user, onLogout, cartVersion, children }) {
  const menu = useRef(null)
  const { data: cart } = useResource(user ? '/account/cart' : null, cartVersion)
  const guest = useGuestCart()
  const cartQuantity = user ? cart?.quantity || 0 : guest.quantity
  useEffect(() => {
    const close = (event) => { if (menu.current && !menu.current.contains(event.target)) menu.current.open = false }
    document.addEventListener('pointerdown', close)
    return () => document.removeEventListener('pointerdown', close)
  }, [])
  return <div className="store-shell"><a className="skip-link" href="#store-main" onClick={(event) => { event.preventDefault(); const main = document.getElementById('store-main'); main?.setAttribute('tabindex', '-1'); main?.focus(); main?.scrollIntoView() }}>Đến nội dung chính</a>
    <div className="store-header-shell"><header className="store-header"><a className="store-brand" href="#/home" aria-label="Safety within reach — Trang chủ"><img src={logo} width="126" height="84" alt="Safety within reach" /></a>
      <nav className="store-nav" aria-label="Điều hướng khách hàng"><a href="#/home">Trang chủ</a><a href="#/home?section=products">Sản phẩm</a></nav>
      <div className="store-header-actions"><a className="cart-link" href="#/cart" aria-label={`Giỏ hàng, ${cartQuantity} sản phẩm`}><span className="cart-icon"><Icon name="cart" size={23} />{cartQuantity ? <span className="cart-count" aria-hidden="true">{cartQuantity > 99 ? '99+' : cartQuantity}</span> : null}</span><span className="cart-text">Giỏ hàng</span></a>
        {user ? <details ref={menu} className="account-dropdown" onKeyDown={(e) => { if (e.key === 'Escape') { menu.current.open = false; menu.current.querySelector('summary').focus() } }}><summary aria-label="Mở menu tài khoản"><span className="avatar">{user.name.slice(0, 1)}</span><span className="account-name">{user.name}</span><Icon name="chevron" size={16} /></summary><div className="account-menu" onClick={() => { menu.current.open = false }}><strong>{user.name}</strong><a href="#/account"><Icon name="users" size={18} />Thông tin tài khoản</a><a href="#/addresses"><Icon name="pin" size={18} />Địa chỉ của tôi</a><a href="#/my-orders"><Icon name="orders" size={18} />Đơn hàng của tôi</a><a href="#/my-bracelets"><Icon name="bracelet" size={18} />Vòng & hồ sơ người đeo</a>{user.role === 1 ? <a href="#/dashboard"><Icon name="dashboard" size={18} />Quản lý</a> : null}<button onClick={onLogout}><Icon name="logout" size={18} />Đăng xuất</button></div></details> : <a className="button" href="#/login">Đăng nhập</a>}
      </div></header></div><main id="store-main">{children}</main><StoreFooter user={user} />
    </div>
}
