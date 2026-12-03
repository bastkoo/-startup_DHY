import { useState } from 'react'
import { api } from '../api'
import { dateTime, money } from '../format'
import useResource from '../hooks/useResource'
import { Empty, Loading, Notice, Pagination } from '../components/UI'

const reasons = { additional_capture: 'Có thêm giao dịch cho cùng hóa đơn', amount_mismatch: 'Số tiền không khớp', invoice_already_paid: 'Hóa đơn đã được ghi nhận trước đó', invoice_cancelled: 'Hóa đơn đã hủy/không còn chờ thanh toán', shipping_not_confirmed: 'Chưa chốt phí giao hàng', invalid_renewal: 'Dữ liệu gia hạn cần kiểm tra', void_after_payment: 'SePay hủy sau khi đã ghi nhận' }

export default function SePayTransactions({ query = '' }) {
  const params = new URLSearchParams(query)
  const resource = useResource(`/admin/payments/sepay?${params}`)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  async function reconcile(row) {
    setBusy(row.reference); setError(''); setMessage('')
    try {
      const result = await api(`/admin/payments/sepay/${row.reference}/reconcile`, { method: 'POST', data: {} })
      setMessage(`Đã đối chiếu ${row.reference}: ${result.status_label}.`); resource.reload()
    } catch (err) { setError(err.message) }
    finally { setBusy('') }
  }
  function search(event) {
    event.preventDefault()
    const next = new URLSearchParams()
    const values = new FormData(event.currentTarget)
    for (const key of ['q', 'status', 'environment']) if (values.get(key)) next.set(key, String(values.get(key)).trim())
    window.location.assign(`#/sepay-payments?${next}`)
  }
  return <><div className="page-heading"><div><h1>Thanh toán SePay</h1><p>Đối chiếu trạng thái từ SePay, kiểm tra môi trường và các giao dịch cần xử lý thêm.</p></div><button className="button secondary" onClick={resource.reload}>Làm mới</button></div>
    <form className="transaction-filters" role="search" key={query} onSubmit={search}><label className="transaction-search">Mã thanh toán hoặc hóa đơn<input name="q" type="search" maxLength={100} defaultValue={params.get('q') || ''} /></label><label>Trạng thái<select name="status" defaultValue={params.get('status') || ''} onChange={(event) => event.currentTarget.form.requestSubmit()}><option value="">Tất cả</option><option value="pending">Chờ thanh toán</option><option value="paid">Đã xác nhận</option><option value="review">Cần đối soát</option><option value="void">SePay đã hủy</option></select></label><label>Môi trường<select name="environment" defaultValue={params.get('environment') || ''} onChange={(event) => event.currentTarget.form.requestSubmit()}><option value="">Tất cả</option><option value="sandbox">Sandbox</option><option value="production">Production</option></select></label><button className="button">Tìm kiếm</button></form>
    <Notice message={resource.error} retry={resource.reload} /><Notice message={error} />{message ? <p className="notice success" role="status">{message}</p> : null}
    {resource.loading ? <Loading /> : resource.data?.items.length ? <><p className="transaction-result">{resource.data.total} giao dịch</p><div className="sepay-admin-list">{resource.data.items.map((row) => <article className="panel sepay-admin-item" key={row.reference}><div className="sepay-admin-title"><div><h2>{row.reference}</h2><p>{row.kind === 'order' ? 'Đơn mua' : 'Gia hạn'} #{row.invoice_id} · {dateTime(row.created_at)}</p></div><strong>{money(row.amount)}</strong></div><div className="sepay-admin-badges"><span className={`order-status order-status-${row.status === 'review' ? 4 : row.status === 'paid' ? 1 : 0}`}>{row.status_label}</span><span className={row.environment === 'sandbox' ? 'sepay-sandbox' : 'sepay-live'}>{row.environment === 'sandbox' ? 'Sandbox · Không phải tiền thật' : 'Production · Tiền thật'}</span></div>{row.review_reason ? <p className="usage-admin-lock">{reasons[row.review_reason] || 'Giao dịch cần kiểm tra thêm.'} Không tự hoàn tiền hoặc sửa thời hạn; kiểm tra với SePay trước khi xử lý.</p> : null}<details><summary>Biên nhận đã đối chiếu ({row.receipts.length})</summary>{row.receipts.length ? row.receipts.map((receipt) => <div className="sepay-receipt" key={`${receipt.transaction_id}-${receipt.type}`}><strong>{receipt.type} · {money(receipt.amount)}</strong><span>{receipt.transaction_id}</span><span>{dateTime(receipt.received_at)}</span></div>) : <p>Chưa có biên nhận thanh toán hoàn tất.</p>}</details><div className="sharing-actions"><a className="button secondary" href={`#/${row.kind === 'order' ? 'manage-order' : 'manage-renewal'}/${row.invoice_id}`}>Xem hóa đơn</a><button className="button" disabled={Boolean(busy)} onClick={() => reconcile(row)}>{busy === row.reference ? 'Đang đối chiếu…' : 'Đối chiếu SePay'}</button></div></article>)}</div><Pagination data={resource.data} onChange={(page) => { const next = new URLSearchParams(params); next.set('page', page); window.location.hash = `/sepay-payments?${next}` }} /></> : !resource.error ? <section className="panel"><Empty title="Chưa có giao dịch phù hợp">Giao dịch xuất hiện khi khách khởi tạo thanh toán SePay.</Empty></section> : null}
  </>
}
