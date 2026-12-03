import { useState } from 'react'
import logo from '../assets/logo.png'
import Icon from './Icon'

import { navigation } from '../navigation'

export default function Layout({ user, page, onLogout, children }) {
  const [menuOpen, setMenuOpen] = useState(false)
  return <div className="app-layout"><a className="skip-link" href="#main" onClick={(event) => { event.preventDefault(); const main = document.getElementById('main'); main?.setAttribute('tabindex', '-1'); main?.focus(); main?.scrollIntoView() }}>Đến nội dung chính</a>
    <aside className={`sidebar ${menuOpen ? 'open' : ''}`}><a href="#/home" className="brand" aria-label="Safety within reach — Trang chủ" onClick={() => setMenuOpen(false)}><img src={logo} width="174" height="116" alt="Safety within reach" /></a><div className="workspace-label">Không gian quản lý</div><nav aria-label="Điều hướng quản lý">{navigation.map((item) => <a key={item.id} href={`#/${item.id}`} className={`nav-link ${page === item.id ? 'active' : ''}`} aria-current={page === item.id ? 'page' : undefined} onClick={() => setMenuOpen(false)}><Icon name={item.icon} /><span>{item.label}</span>{item.upcoming ? <span className="soon-dot" title="Chưa triển khai" /> : null}</a>)}</nav><div className="sidebar-note"><Icon name="info" size={18} /><p>Xác nhận thanh toán gia hạn sau khi đã thu đủ tiền từ khách hàng.</p></div><div className="sidebar-user"><span className="avatar">{user.name?.slice(0, 1)}</span><div><strong>{user.name}</strong><small>Quản lý</small></div><button className="icon-button" title="Đăng xuất" aria-label="Đăng xuất" onClick={onLogout}><Icon name="logout" /></button></div></aside>
    <div className="app-body"><header className="topbar"><div><button className="icon-button menu-button" aria-label="Mở hoặc đóng menu" aria-expanded={menuOpen} onClick={() => setMenuOpen(!menuOpen)}><Icon name={menuOpen ? 'close' : 'menu'} /></button><span>Quản trị hệ thống</span><span className="breadcrumb-divider">/</span><strong>{navigation.find((item) => item.id === page)?.label || 'Tổng quan'}</strong></div><span className="topbar-role"><span className="presence-dot" />Quản lý</span></header><main id="main" className="main-content" key={page}>{children}</main><footer className="app-footer"><span>Safety within reach</span><span>Vòng tay NFC & QR</span></footer></div>
  </div>
}
