export default function AccountNav({ active }) {
  return <nav className="account-tabs" aria-label="Tài khoản của tôi">{[['account', 'Thông tin cá nhân'], ['addresses', 'Địa chỉ'], ['my-bracelets', 'Vòng & hồ sơ người đeo']].map(([id, name]) => <a key={id} href={`#/${id}`} className={active === id ? 'active' : ''} aria-current={active === id ? 'page' : undefined}>{name}</a>)}</nav>
}
