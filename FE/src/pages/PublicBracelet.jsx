import { useEffect, useState } from 'react'
import { api } from '../api'
import logo from '../assets/logo.png'
import Icon from '../components/Icon'
import { Empty, Loading, Notice } from '../components/UI'

function MedicalSection({ title, icon, items, priority = false }) {
  return <section className={`emergency-section emergency-health ${priority ? 'emergency-priority' : ''}`}>
    <div className="emergency-section-heading"><span><Icon name={icon} size={23} /></span><div><h2>{title}</h2>{priority ? <p>Thông tin cần ưu tiên khi hỗ trợ người đeo.</p> : null}</div></div>
    {items.length ? <ul className="emergency-health-list">{items.map((item, index) => <li key={index}><strong>{item.name}</strong><span className="emergency-verification"><Icon name={item.verified ? 'check' : 'info'} size={14} />{item.verified ? 'Đã được quản lý duyệt' : 'Thông tin chưa duyệt'}</span></li>)}</ul> : <p className="emergency-empty">Chưa có thông tin được chia sẻ.</p>}
  </section>
}

export default function PublicBracelet({ token }) {
  const [state, setState] = useState({ loading: true, data: null, error: '', unavailable: false })
  const [retry, setRetry] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    const robots = document.createElement('meta')
    robots.name = 'robots'; robots.content = 'noindex, nofollow, noarchive'; document.head.appendChild(robots)
    const title = document.title
    document.title = 'Thông tin khẩn cấp · Safety within reach'
    const load = () => api('/public/bracelets/lookup', { method: 'POST', data: { token }, signal: controller.signal, anonymous: true })
      .then((data) => { if (!controller.signal.aborted) setState({ loading: false, data, error: '', unavailable: false }) })
      .catch((error) => { if (!controller.signal.aborted) setState({ loading: false, data: null, error: error.message, unavailable: error.status === 404 }) })
    load()
    const refresh = () => { if (document.visibilityState === 'visible') load() }
    const timer = window.setInterval(refresh, 60000)
    document.addEventListener('visibilitychange', refresh)
    return () => { controller.abort(); window.clearInterval(timer); document.removeEventListener('visibilitychange', refresh); robots.remove(); document.title = title }
  }, [token, retry])
  const profile = state.data
  return <div className="emergency-page">
    <header className="emergency-header"><a href="#/home" aria-label="Safety within reach — Về trang chủ"><img src={logo} width="105" height="70" alt="Safety within reach" /></a><span><Icon name="heart" size={17} />Thông tin khẩn cấp</span></header>
    <main className="emergency-main">
      {state.loading ? <Loading /> : state.unavailable ? <Empty title="Liên kết vòng không khả dụng">Vòng có thể đã hết hạn, tạm tắt chia sẻ hoặc liên kết đã được thay đổi. Vui lòng liên hệ chủ vòng.</Empty> : state.error ? <Notice message={state.error} retry={() => { setState({ loading: true, data: null, error: '' }); setRetry((value) => value + 1) }} /> : profile ? <>
        <section className="emergency-person"><span className="emergency-symbol"><Icon name="users" size={28} /></span><div><h1>{profile.wearer_name}</h1><p>Thông tin của người đeo vòng. Nếu cần hỗ trợ, vui lòng xem các lưu ý và liên hệ người thân bên dưới.</p></div></section>
        {profile.conditions.length ? <MedicalSection title="Bệnh & dị ứng ưu tiên" icon="alert" items={profile.conditions} priority /> : null}
        <section className="emergency-section" id="emergency-contacts" tabIndex={-1}>
          <div className="emergency-section-heading"><span><Icon name="phone" size={23} /></span><div><h2>Liên hệ khẩn cấp</h2><p>Chạm Gọi ngay để liên lạc với người thân.</p></div></div>
          {profile.contacts.length ? profile.contacts.map((contact, index) => <article className="emergency-contact" key={index}><div className="emergency-contact-person"><span className="emergency-contact-icon"><Icon name="users" size={21} /></span><div><strong>{contact.name}</strong><p>{contact.relationship}</p><a href={`tel:${contact.phone}`}>{contact.phone}</a></div></div><a className="button" href={`tel:${contact.phone}`} aria-label={`Gọi ${contact.name}`}><Icon name="phone" size={18} />Gọi ngay</a></article>) : <p className="emergency-empty">Chưa có người liên hệ được cung cấp.</p>}
        </section>
        <MedicalSection title="Nhóm máu" icon="droplet" items={profile.blood_groups} />
        <MedicalSection title="Thuốc đang dùng" icon="medication" items={profile.medications} />
        <div className="emergency-source"><Icon name="info" size={20} /><p>Thông tin do người đeo hoặc người giám hộ cung cấp. Các mục chưa duyệt đã được ghi rõ; mục chưa có dữ liệu không có nghĩa là người đeo không có bệnh hoặc dị ứng.</p></div>
      </> : null}
    </main>
    <footer className="emergency-footer"><Icon name="bracelet" size={18} /><span>Safety within reach · Vòng tay NFC & QR</span></footer>
  </div>
}
