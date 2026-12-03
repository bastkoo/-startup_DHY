import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import useResource from '../hooks/useResource'
import { validateSePayForm } from '../sepayForm'
import Icon from './Icon'
import { Loading, Notice } from './UI'

export default function SePayPayment({ kind, id, total, onUpdated }) {
  const path = `/account/${kind === 'order' ? 'orders' : 'renewals'}/${id}/payment`
  const resource = useResource(path, total, { keepPreviousData: true })
  const [checkout, setCheckout] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const form = useRef(null)
  const submitted = useRef(null)
  const info = resource.data
  useEffect(() => {
    if (checkout && form.current && submitted.current !== checkout) {
      submitted.current = checkout
      form.current.submit()
    }
  }, [checkout])
  async function pay() {
    setBusy(true); setError(''); setMessage('')
    try {
      const result = await api(path, { method: 'POST', data: { environment: info.environment, expected_total: total } })
      setCheckout(validateSePayForm(result, info.environment, total))
    } catch (err) { setError(err.message); resource.reload() }
    finally { setBusy(false) }
  }
  async function check() {
    setBusy(true); setError(''); setMessage('')
    try {
      const result = await api(path + '/reconcile', { method: 'POST', data: {} })
      setMessage(result.status === 'paid' ? 'SePay đã xác nhận thanh toán.' : result.status === 'review' ? 'Giao dịch cần quản lý đối soát. Vui lòng liên hệ quản lý.' : result.status === 'void' ? 'SePay đã hủy giao dịch này.' : 'SePay chưa ghi nhận thanh toán hoàn tất.')
      resource.reload(); onUpdated?.()
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }
  const environment = info?.payment?.environment || info?.environment
  return <section className="sepay-payment"><div className="sepay-heading"><Icon name="qr" size={23} /><h2>Thanh toán SePay</h2></div>
    <Notice message={resource.error} retry={resource.reload} />{!info && resource.loading ? <Loading /> : info ? <>
      {environment === 'sandbox' ? <p className="sepay-sandbox" role="status">Sandbox · Thử nghiệm, không thu tiền thật.</p> : <p className="sepay-live">Production · Thanh toán thật.</p>}
      {info.payment ? <p className="sepay-reference">Mã thanh toán: <strong>{info.payment.reference}</strong><span>{info.payment.status_label}</span></p> : null}
      {info.message && !info.can_pay ? <p className="sepay-note">{info.message}</p> : null}
      {info.payment?.needs_review ? <p className="usage-admin-lock">SePay đã có thông tin cần kiểm tra thêm. Không thanh toán lại; liên hệ quản lý để đối soát.</p> : null}
      <div className="sepay-actions">{info.can_pay ? <button className="button" type="button" onClick={pay} disabled={busy || resource.loading}><Icon name="qr" size={18} />{busy ? 'Đang xử lý…' : 'Thanh toán qua SePay'}</button> : null}{info.payment ? <button className="button secondary" type="button" onClick={check} disabled={busy}>Kiểm tra thanh toán</button> : <button className="text-button" type="button" onClick={resource.reload} disabled={busy}>Cập nhật trạng thái</button>}</div>
      <p className="sepay-note">Bạn sẽ thanh toán trên trang SePay. Hệ thống chỉ ghi nhận sau khi backend đối chiếu với SePay; thông báo quay về thành công chưa phải xác nhận đã trả tiền.</p>
    </> : null}<Notice message={error} />{message ? <p role="status" className="sepay-note">{message}</p> : null}
    {checkout ? <form ref={form} method="POST" action={checkout.action} hidden>{checkout.fields.map((field) => <input key={field.name} type="hidden" name={field.name} value={field.value} readOnly />)}</form> : null}
  </section>
}
