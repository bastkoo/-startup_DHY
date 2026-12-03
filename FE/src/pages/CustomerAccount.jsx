import AccountNav from '../components/AccountNav'
import { Notice } from '../components/UI'
import useAction from '../hooks/useAction'
import { currentYear } from '../format'

export default function CustomerAccount({ user, onUserChange }) {
  const action = useAction()
  async function save(event) {
    event.preventDefault()
    const values = Object.fromEntries(new FormData(event.currentTarget))
    const result = await action.run('/account/profile', { method: 'PUT', data: { name: values.name, birth_year: Number(values.birth_year) } })
    if (result) onUserChange(result)
  }
  return <div className="store-container customer-page"><div className="page-heading"><div><h1>Tài khoản của tôi</h1><p>Thông tin dùng cho tài khoản của bạn.</p></div></div><AccountNav active="account" /><section className="panel account-form-panel"><h2>Thông tin cá nhân</h2><form onSubmit={save}><div className="form-grid"><label>Họ và tên<input name="name" defaultValue={user.name} required maxLength={255} autoComplete="name" /></label><label>Năm sinh<input name="birth_year" type="number" min="1900" max={currentYear} step="1" inputMode="numeric" defaultValue={user.birth_year || ''} required /></label><label>Số điện thoại<input value={user.phone} readOnly autoComplete="tel" /><small>Số điện thoại đang dùng để đăng nhập.</small></label></div><Notice message={action.error} />{action.message ? <p className="success-text" role="status">{action.message}</p> : null}<div className="form-actions"><button className="button" disabled={action.busy}>{action.busy ? 'Đang lưu…' : 'Lưu thông tin'}</button></div></form></section></div>
}
