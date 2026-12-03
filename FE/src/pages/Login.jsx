import { useState } from 'react'
import { api, setToken } from '../api'
import Icon from '../components/Icon'
import { Notice } from '../components/UI'
import logo from '../assets/logo.png'
import { currentYear } from '../format'

export default function Login({ onLogin }) {
  const [phone, setPhone] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [registering, setRegistering] = useState(false)
  const [name, setName] = useState('')
  const [birthYear, setBirthYear] = useState('')
  async function submit(event) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      const result = await api(registering ? '/auth/register' : '/auth/login', {
        method: 'POST', data: registering ? { phone, name, birth_year: Number(birthYear) } : { phone },
      })
      if (result.registration_required) {
        setPhone(result.phone)
        setRegistering(true)
        return
      }
      setToken(result.token)
      onLogin(result.user)
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }
  return <main className="login-layout">
    <section className="login-story"><img src={logo} width="210" height="140" alt="Safety within reach" className="login-logo" /><div className="login-copy"><h1>Mỗi chiếc vòng.<br />Một kết nối an tâm.</h1><p>Không gian quản lý vòng tay NFC & QR.<br />Chăm sóc từng kết nối, từ một nơi.</p></div><div className="story-footer"><Icon name="bracelet" /><span>Safety within reach</span></div></section>
    <section className="login-main"><div className="login-form-wrap"><span className="login-symbol"><Icon name="lock" size={24} /></span>
      <h2>{registering ? 'Chào mừng bạn' : 'Đăng nhập'}</h2>
      <p>{registering ? 'Số điện thoại này chưa có tài khoản. Thêm thông tin để tạo tài khoản của bạn.' : 'Nhập số điện thoại để đăng nhập hoặc tạo tài khoản mới.'}</p>
      <form onSubmit={submit}>
        <label htmlFor="phone">Số điện thoại</label><input id="phone" name="phone" type="tel" autoComplete="tel" inputMode="tel" required maxLength={20} placeholder="Nhập số điện thoại…" value={phone} readOnly={registering} onChange={(e) => setPhone(e.target.value)} aria-describedby="login-help" />
        {registering ? <div className="registration-fields"><label>Họ và tên<input name="name" autoComplete="name" required maxLength={255} value={name} onChange={(e) => setName(e.target.value)} /></label><label>Năm sinh<input name="birth_year" type="number" inputMode="numeric" min="1900" max={currentYear} step="1" required value={birthYear} onChange={(e) => setBirthYear(e.target.value)} /></label><button type="button" className="text-button" disabled={busy} onClick={() => { setRegistering(false); setError('') }}>Dùng số điện thoại khác</button></div> : null}
        <Notice message={error} /><button className="button login-submit" disabled={busy}>{busy ? 'Đang xử lý…' : registering ? 'Tạo tài khoản' : 'Tiếp tục'}<Icon name="arrow" /></button><p className="form-help" id="login-help">Phiên bản thử nghiệm: đăng nhập bằng số điện thoại, chưa yêu cầu mật khẩu hoặc OTP.</p>
      </form><a className="text-button" href="#/home">Về trang chủ</a></div><p className="login-bottom">Hệ thống vòng tay NFC & QR</p></section>
  </main>
}
