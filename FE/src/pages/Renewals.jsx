import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { dateTime, money } from '../format'
import { Confirm, Empty, Loading, Notice, Pagination } from '../components/UI'
import Icon from '../components/Icon'
import useResource from '../hooks/useResource'
import TransactionFilters from '../components/TransactionFilters'
import { detailHref, listHref } from '../transactionLinks'
import TransactionCard from '../components/TransactionCard'
import SePayPayment from '../components/SePayPayment'

export function RenewalCheckout({ usage }) {
  const [months, setMonths] = useState('1')
  const [page, setPage] = useState(1)
  const preview = useResource(`/account/usages/${usage.id}/renewal-preview?months=${months}`)
  const history = useResource(`/account/usages/${usage.id}/renewals?page=${page}`)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const request = useRef(null)
  async function submit(event) {
    event.preventDefault()
    if (busy || !preview.data) return
    request.current ||= { months: Number(months), quote_id: preview.data.quote_id, request_id: crypto.randomUUID(), consent: new FormData(event.currentTarget).get('consent') === 'on' }
    setBusy(true); setPending(true); setError('')
    try {
      const result = await api(`/account/usages/${usage.id}/renewals`, { method: 'POST', data: request.current })
      window.location.hash = `/renewal/${result.id}`
    } catch (err) {
      setError(err.message)
      if ([400, 404, 409].includes(err.status)) { request.current = null; setPending(false); preview.reload() }
    } finally { setBusy(false) }
  }
  const quote = preview.data
  return <section className="renewal-checkout"><div className="panel renewal-confirm-panel"><h2>Xác nhận gia hạn</h2><p>Vòng của {usage.wearer_name}</p>
    {usage.admin_locked || quote?.admin_locked ? <p className="usage-admin-lock" role="status">Vòng đang bị quản lý khóa. Gia hạn chỉ cộng thời gian, không gỡ khóa này. Vui lòng liên hệ quản lý trước khi thanh toán nếu bạn cần mở lại quyền truy cập.</p> : null}
    <form onSubmit={submit}><label>Số tháng gia hạn<select value={months} disabled={busy || pending} onChange={(event) => setMonths(event.target.value)}>{Array.from({ length: 36 }, (_, index) => <option key={index + 1} value={index + 1}>{index + 1} tháng</option>)}</select></label>
      <Notice message={preview.error} retry={preview.reload} />{preview.loading ? <Loading /> : quote ? <>
        <dl className="renewal-facts"><div><dt>Giá gia hạn mỗi tháng</dt><dd>{money(quote.unit_price)}</dd></div><div><dt>Ngày hết hạn hiện tại</dt><dd>{dateTime(quote.current_end_date)}</dd></div><div><dt>Sau khi thanh toán được xác nhận</dt><dd>{dateTime(quote.proposed_end_date)}</dd></div><div className="renewal-total"><dt>Tổng thanh toán</dt><dd>{money(quote.total)}</dd></div></dl>
        <p className="renewal-hint">Số tháng được cộng vào ngày hết hạn hiện tại, kể cả vòng đã hết hạn. Hạn chỉ thay đổi sau khi xác nhận đã thu tiền; mở trang thanh toán chưa gia hạn vòng.</p>
      </> : null}<Notice message={error} />{pending && !busy ? <p className="renewal-hint">Chưa xác định được kết quả. Thử lại cùng yêu cầu để tránh tạo trùng.</p> : null}
      <label className="checkbox-label renewal-consent"><input name="consent" type="checkbox" required disabled={busy || pending} />Tôi là người đeo hoặc người giám hộ được phép và đồng ý mở lại chia sẻ khi gia hạn thành công và vòng đủ điều kiện hoạt động: tên người đeo, liên hệ, bệnh/dị ứng ưu tiên, nhóm máu và thuốc đang dùng. Khóa của quản lý không tự được gỡ.</label>
      <button className="button" disabled={busy || preview.loading || !quote}>{busy ? 'Đang tạo yêu cầu…' : pending ? 'Thử lại yêu cầu' : 'Tiếp tục thanh toán QR'}<Icon name="arrow" size={18} /></button>
    </form></div>
    <section className="renewal-history"><h2>Lịch sử yêu cầu gia hạn</h2><Notice message={history.error} retry={history.reload} />{history.loading ? <Loading /> : history.data?.items.length ? <><div className="renewal-history-list">{history.data.items.map((row) => <a key={row.id} href={`#/renewal/${row.id}`}><div><strong>Yêu cầu #{row.id} · {row.months} tháng</strong><span>{row.status_label}</span></div><strong>{money(row.total)}</strong></a>)}</div><Pagination data={history.data} onChange={setPage} /></> : !history.error ? <p>Chưa có yêu cầu gia hạn.</p> : null}</section>
  </section>
}

export function RenewalPayment({ id, admin = false, listQuery = '' }) {
  const resource = useResource(`/${admin ? 'admin' : 'account'}/renewals/${id}`, 0, { keepPreviousData: true })
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const row = resource.data
  const { reload } = resource
  useEffect(() => { window.scrollTo({ top: 0, behavior: 'instant' }) }, [id])
  useEffect(() => {
    if (!row || row.paid || row.status !== 0) return
    const refresh = () => { if (document.visibilityState === 'visible') reload() }
    const timer = window.setInterval(refresh, 30000)
    document.addEventListener('visibilitychange', refresh)
    return () => { window.clearInterval(timer); document.removeEventListener('visibilitychange', refresh) }
  }, [row, reload])
  async function markPaid() {
    setBusy(true); setError('')
    try { await api(`/admin/renewals/${id}/confirm-payment`, { method: 'POST', data: { paid: true } }); setConfirming(false); reload() }
    catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }
  return <div className={admin ? 'renewal-payment' : 'store-container customer-page renewal-payment'}>
    <div className="page-heading"><div><h1>{row?.paid ? 'Gia hạn thành công' : admin ? 'Duyệt yêu cầu gia hạn' : 'Thanh toán gia hạn'}</h1><p>Yêu cầu #{id} · Kiểm tra thông tin và trạng thái thanh toán.</p></div><a className="button secondary" href={admin ? listHref('renewals', listQuery) : '#/my-bracelets'}>{admin ? 'Danh sách gia hạn' : 'Về vòng của tôi'}</a></div>
    <Notice message={resource.error} retry={reload} />
    {!row && resource.loading ? <Loading /> : row ? <>
      {admin && !row.paid && row.status === 0 && row.unit_price !== null && !row.sepay?.payment ? <section className="panel renewal-review-actions"><div><h2>Xác nhận thu tiền</h2><p>Vòng của {row.wearer_name} · {row.months} tháng · <strong>{money(row.total)}</strong></p></div><button className="button" disabled={busy || resource.loading} onClick={() => { setError(''); setConfirming(true) }}>Xác nhận đã thu đủ tiền</button></section> : null}
      {row.sepay?.payment?.environment === 'sandbox' ? <p className="sepay-sandbox">Sandbox · Gia hạn thử nghiệm, không thu tiền thật.</p> : null}
      {admin && row.sepay?.payment ? <a className="button secondary" href={`#/sepay-payments?q=${row.id}`}>Đối chiếu thanh toán SePay</a> : null}
      <section className="panel renewal-confirm-panel"><span className={`status ${row.paid ? '' : 'locked'}`}>{row.status_label}</span><h2>Yêu cầu gia hạn #{row.id}</h2><p>Vòng của {row.wearer_name} · #{row.usage_id}</p>
        {row.admin_locked ? <p className="usage-admin-lock" role="status">Vòng đang bị quản lý khóa. Gia hạn không tự gỡ khóa này; liên hệ quản lý để kiểm tra quyền truy cập.</p> : null}
        <dl className="renewal-facts"><div><dt>Số tháng gia hạn</dt><dd>{row.months} tháng</dd></div><div><dt>Giá mỗi tháng</dt><dd>{row.unit_price === null ? 'Chưa có thông tin' : money(row.unit_price)}</dd></div><div><dt>{row.paid ? 'Thời gian được cộng đến' : 'Dự kiến sau khi thanh toán'}</dt><dd>{dateTime(row.end_date)}</dd></div><div><dt>Hạn hiện tại của vòng</dt><dd>{dateTime(row.current_end_date)}</dd></div><div className="renewal-total"><dt>Tổng thanh toán</dt><dd>{money(row.total)}</dd></div></dl>
        {row.paid ? <p className="success-text" role="status">{row.has_snapshot ? <>Đã ghi nhận thanh toán. Hạn sử dụng đã được cộng thêm {row.months} tháng lúc {dateTime(row.paid_at)}.</> : 'Hóa đơn cũ đã được ghi nhận thanh toán.'}</p> : !admin ? <SePayPayment key={`${row.total}-${row.paid}`} kind="renewal" id={id} total={row.total} onUpdated={reload} /> : null}
        {row.paid && row.expired ? <p className="danger-text">Ngày hết hạn sau khi cộng vẫn nằm trong quá khứ. Vòng vẫn tự khóa; cần gia hạn thêm để có hạn sử dụng còn hiệu lực.</p> : row.paid && row.sharing_enabled ? <p className="success-text">Vòng đã mở lại. Bạn có thể cấu hình và chủ động bật/tắt chia sẻ.</p> : null}
        <div className="sharing-actions"><button className="button secondary" onClick={reload} disabled={resource.loading}>Kiểm tra trạng thái</button>{!admin ? <a className="text-button" href={`#/my-bracelets?usage=${row.usage_id}&renew=1`}>Xem thông tin gia hạn của vòng</a> : null}{!admin && row.paid && !row.expired ? <a className="button" href={`#/my-bracelets?usage=${row.usage_id}`}>Cấu hình vòng</a> : null}</div>
      </section>
    </> : null}
    {confirming ? <Confirm title="Xác nhận đã thu tiền gia hạn?" danger={false} busy={busy} error={error} onClose={() => setConfirming(false)} onConfirm={markPaid}>Chỉ xác nhận khi đã thu đủ {money(row.total)}. Hệ thống sẽ cộng {row.months} tháng vào hạn hiện tại của vòng #{row.usage_id}. Yêu cầu có đồng ý mở lại sẽ tự bật chia sẻ nếu hạn mới còn hiệu lực và vòng không bị quản lý khóa.</Confirm> : null}
  </div>
}

export default function AdminRenewals({ query = '' }) {
  const params = new URLSearchParams(query)
  const resource = useResource(`/admin/renewals?${params}`)
  const filtered = ['q', 'status', 'payment'].some((key) => params.get(key))
  return <><div className="page-heading"><div><h1>Gia hạn vòng</h1><p>Chọn yêu cầu để kiểm tra và xác nhận sau khi đã thu đủ tiền.</p></div><button className="button secondary" onClick={resource.reload}>Làm mới</button></div>
    <TransactionFilters route="renewals" query={query} renewal /><Notice message={resource.error} retry={resource.reload} />
    {resource.loading ? <Loading /> : resource.data?.items.length ? <><p className="transaction-result" role="status">{resource.data.total} yêu cầu{filtered ? ' phù hợp' : ''}</p><div className="transaction-list">{resource.data.items.map((row) => <TransactionCard key={row.id} href={detailHref('manage-renewal', row.id, query)} environment={row.sepay?.payment?.environment} code={`Gia hạn #${row.id}`} name={`Vòng của ${row.wearer_name}`} meta={`Vòng #${row.usage_id} · ${dateTime(row.created_at)}`} quantity={`${row.months} tháng`} statusLabel={row.status_label} statusValue={row.paid ? 1 : row.status === 4 ? 4 : 0} total={row.total} />)}</div><Pagination data={resource.data} onChange={(page) => { window.location.hash = listHref('renewals', query, page) }} /></> : !resource.error ? <section className="panel"><Empty title={filtered ? 'Không tìm thấy yêu cầu phù hợp' : 'Chưa có yêu cầu gia hạn'} action={filtered ? <a href="#/renewals" className="button secondary">Xóa bộ lọc</a> : null}>{filtered ? 'Thử từ khóa khác hoặc thay đổi bộ lọc trạng thái.' : 'Yêu cầu của khách hàng sẽ xuất hiện tại đây.'}</Empty></section> : null}
  </>
}
