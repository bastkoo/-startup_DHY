import Icon from './Icon'
import '../styles/home-sections.css'

const profileItems = [
  { icon: 'users', title: 'Người liên hệ khẩn cấp', detail: 'Lưu tên, số điện thoại và mối quan hệ với người đeo.' },
  { icon: 'heart', title: 'Thông tin sức khỏe', detail: 'Cập nhật nhóm máu, tiền sử bệnh, dị ứng và thuốc đang dùng.' },
  { icon: 'bracelet', title: 'Riêng cho từng người đeo', detail: 'Chọn đúng vòng để xem và chỉnh sửa đúng hồ sơ.' },
]

const questions = [
  ['Chưa đăng nhập có thêm vòng vào giỏ được không?', 'Có. Bạn có thể chọn vòng và lưu vào giỏ tạm trong phiên trình duyệt. Khi đăng nhập hoặc tạo tài khoản thành công, giỏ tạm được gộp vào giỏ tài khoản.'],
  ['Làm thế nào để cập nhật thông tin người đeo?', 'Đăng nhập, mở menu avatar và chọn “Vòng & hồ sơ người đeo”. Với vòng đã được gắn vào tài khoản, bạn có thể thêm hoặc chỉnh sửa thông tin của người đeo tương ứng.'],
  ['Các vòng có dùng chung một hồ sơ không?', 'Không. Liên hệ khẩn cấp, nhóm máu, tiền sử bệnh và thuốc được lưu riêng cho từng vòng đang sử dụng. Bạn chọn vòng trước khi cập nhật thông tin.'],
  ['Ưu đãi khi mua nhiều vòng được tính như thế nào?', 'Hệ thống tính tổng số vòng trong giỏ và chọn mức phần trăm giảm cao nhất đủ điều kiện trong các chương trình còn hiệu lực. Các mức giảm không cộng dồn. Bạn có thể xem tổng dự kiến trong giỏ hàng.'],
]

export default function HomeSections({ user }) {
  const profileLink = user ? '#/my-bracelets' : '#/login?next=my-bracelets'
  return (
    <div className="home-sections store-container">
      <section className="home-profile-story" aria-labelledby="profile-story-heading">
        <div className="home-story-copy" data-reveal="left">
          <h2 id="profile-story-heading">Một chiếc vòng.<br />Thông tin cho đúng người.</h2>
          <p>Những người bạn quan tâm có những thông tin cần lưu ý khác nhau. Quản lý từng hồ sơ riêng, để việc cập nhật luôn rõ ràng và dễ tìm.</p>
          <ul className="home-profile-features">
            {profileItems.map((item) => <li key={item.title}><span className="home-feature-icon"><Icon name={item.icon} size={22} /></span><div><h3>{item.title}</h3><p>{item.detail}</p></div></li>)}
          </ul>
          <a className="text-button" href={profileLink}>Đến hồ sơ người đeo<Icon name="arrow" size={18} /></a>
        </div>

        <div className="home-profile-map" data-reveal="right" role="group" aria-label="Các mục thông tin được lưu riêng cho từng vòng">
          <div className="home-map-heading"><span className="home-map-ring"><Icon name="bracelet" size={48} /></span><h3>Vòng của bạn</h3><p>Một người đeo, một hồ sơ riêng</p></div>
          <div className="home-map-connector" aria-hidden="true" />
          <div className="home-map-items">{[
            ['users', 'Liên hệ khẩn cấp'], ['heart', 'Sức khỏe & dị ứng'], ['medication', 'Thuốc đang dùng'], ['droplet', 'Nhóm máu'],
          ].map(([icon, label], index) => <div key={label} data-reveal="lift" style={{ '--reveal-delay': `${index * 65}ms` }}><Icon name={icon} size={23} /><span>{label}</span></div>)}</div>
          <a href={profileLink} className="home-map-link">Quản lý thông tin<Icon name="arrow" size={17} /></a>
        </div>
      </section>

      <section className="home-journey" aria-labelledby="journey-heading" data-reveal="lift">
        <div className="home-section-intro"><h2 id="journey-heading">Bắt đầu thật đơn giản</h2><p>Từ chọn mẫu vòng đến chăm sóc thông tin của người đeo.</p></div>
        <ol className="home-journey-steps">
          <li data-reveal="lift"><span className="journey-number" aria-hidden="true">1</span><div><h3>Chọn chiếc vòng phù hợp</h3><p>Xem hình ảnh, giá và mô tả chi tiết. Thêm những mẫu bạn muốn vào giỏ.</p><a href="#/home?section=products">Khám phá vòng tay<Icon name="arrow" size={16} /></a></div></li>
          <li data-reveal="lift" style={{ '--reveal-delay': '90ms' }}><span className="journey-number" aria-hidden="true">2</span><div><h3>Lưu giỏ hàng của bạn</h3><p>Đăng nhập bằng số điện thoại để lưu giỏ vào tài khoản và xem ưu đãi theo số lượng.</p><a href="#/cart">Xem giỏ hàng<Icon name="arrow" size={16} /></a></div></li>
          <li data-reveal="lift" style={{ '--reveal-delay': '180ms' }}><span className="journey-number" aria-hidden="true">3</span><div><h3>Cập nhật khi vòng được cấp</h3><p>Với vòng đã gắn vào tài khoản, thêm người liên hệ và thông tin riêng cho từng người đeo.</p><a href={profileLink}>Đến vòng của tôi<Icon name="arrow" size={16} /></a></div></li>
        </ol>
      </section>

      <section className="home-faq" aria-labelledby="faq-heading">
        <div className="home-faq-intro" data-reveal="left"><span className="home-faq-symbol"><Icon name="info" size={27} /></span><h2 id="faq-heading">Bạn đang thắc mắc?</h2><p>Một vài điều hữu ích trước khi chọn vòng và bắt đầu quản lý thông tin.</p><a href="#/home?section=products" className="text-button">Tiếp tục chọn vòng<Icon name="arrow" size={18} /></a></div>
        <div className="home-faq-list">{questions.map(([question, answer], index) => <details key={question} data-reveal="lift" style={{ '--reveal-delay': `${Math.min(index, 2) * 60}ms` }}><summary><span>{question}</span><span className="faq-toggle"><Icon name="plus" size={18} /></span></summary><div className="faq-answer"><p>{answer}</p></div></details>)}</div>
      </section>
    </div>
  )
}
