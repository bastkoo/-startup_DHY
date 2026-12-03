import logo from '../assets/logo.png'
import { currentYear } from '../format'
import Icon from './Icon'

export default function StoreFooter({ user }) {
  const accountLink = (page) => user || page === 'cart' ? `#/${page}` : `#/login?next=${page}`

  function scrollToTop() {
    window.scrollTo({
      top: 0,
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
    })
  }

  return (
    <footer className="store-footer">
      <div className="store-container">
        <div className="footer-invitation">
          <div>
            <h2>Giữ kết nối. Gửi an tâm.</h2>
            <p>Chọn một chiếc vòng cho người bạn luôn quan tâm.</p>
          </div>
          <a className="button" href="#/home?section=products">
            Khám phá vòng tay <Icon name="arrow" size={18} />
          </a>
        </div>

        <div className="footer-columns">
          <div className="footer-brand">
            <a href="#/home" aria-label="Safety within reach — Trang chủ">
              <img src={logo} width="180" height="120" alt="Safety within reach" loading="lazy" />
            </a>
            <p>Vòng tay NFC & QR hỗ trợ kết nối thông tin khẩn cấp. Để những thông tin cần thiết luôn ở trong tầm tay.</p>
            <span className="footer-brand-detail"><Icon name="bracelet" size={18} />Một chiếc vòng, một kết nối an tâm.</span>
          </div>

          <nav className="footer-link-group" aria-label="Khám phá sản phẩm">
            <h3>Khám phá</h3>
            <a href="#/home">Trang chủ</a>
            <a href="#/home?section=products">Các mẫu vòng tay</a>
            <a href={accountLink('cart')}>Giỏ hàng của bạn</a>
          </nav>

          <nav className="footer-link-group" aria-label="Quản lý tài khoản">
            <h3>Không gian của bạn</h3>
            <a href={accountLink('account')}>Thông tin tài khoản</a>
            <a href={accountLink('my-bracelets')}>Vòng & hồ sơ người đeo</a>
            <a href={accountLink('addresses')}>Địa chỉ của tôi</a>
          </nav>
          <nav className="footer-link-group" aria-label="Hỗ trợ và chính sách">
            <h3>Hỗ trợ & thông tin</h3>
            <a href="#/privacy">Chính sách bảo mật</a>
            <a href="#/guide">Hướng dẫn sử dụng</a>
            <a href="#/faq">Câu hỏi thường gặp</a>
          </nav>
        </div>

        <div className="footer-bottom">
          <p>© {currentYear} <span translate="no">Safety within reach</span></p>
          <span>Chăm sóc từng kết nối, mỗi ngày.</span>
          <button className="footer-back-top" onClick={scrollToTop}>
            Lên đầu trang <Icon name="arrow" size={16} />
          </button>
        </div>
      </div>
    </footer>
  )
}
