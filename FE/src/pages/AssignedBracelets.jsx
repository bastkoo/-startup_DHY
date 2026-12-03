import { useEffect, useState } from 'react'
import { api } from '../api'
import { dateTime } from '../format'
import useResource from '../hooks/useResource'
import UsageCountdown from '../components/UsageCountdown'
import Icon from '../components/Icon'
import { Confirm, Empty, Loading, Notice, Pagination } from '../components/UI'

function statusClass(row) {
  return row.admin_locked || row.expired || row.owner.locked ? 4 : row.public_accessible ? 1 : 0
}

function AssignedDetail({ id, back }) {
  const resource = useResource(`/admin/usages/${id}`, 0, { keepPreviousData: true })
  const [pending, setPending] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const row = resource.data
  const { reload } = resource
  useEffect(() => { window.scrollTo({ top: 0, behavior: 'instant' }) }, [id])
  useEffect(() => {
    const refresh = () => { if (!document.hidden && !pending && !busy) reload() }
    const timer = window.setInterval(refresh, 60000)
    window.addEventListener('focus', refresh)
    return () => { window.clearInterval(timer); window.removeEventListener('focus', refresh) }
  }, [pending, busy, reload])
  async function save() {
    setBusy(true); setError('')
    try {
      const result = await api(`/admin/usages/${id}`, { method: 'PUT', data: pending })
      setMessage(result.admin_locked ? 'Đã khóa vòng. Liên kết QR/NFC không thể truy cập.' : 'Đã gỡ khóa của quản lý. Quyền truy cập tiếp tục phụ thuộc thời hạn và lựa chọn chia sẻ của chủ vòng.')
      setPending(null); resource.reload()
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }
  function prepare(event) {
    event.preventDefault()
    setError(''); setMessage('')
    setPending({ locked: !row.admin_locked, reason: new FormData(event.currentTarget).get('reason') || '', version: row.version })
  }
  return <><div className="page-heading"><div><h1>Quản lý vòng #{id}</h1><p>Kiểm tra thông tin và quản lý quyền truy cập của vòng đã cấp.</p></div><a className="button secondary" href={back}>Về danh sách vòng</a></div><Notice message={resource.error} retry={resource.reload} />{message ? <p className="notice success" role="status">{message}</p> : null}
    {!row && resource.loading ? <Loading /> : row ? <>
      <section className="panel assigned-control"><div><span className={`order-status order-status-${statusClass(row)}`}>{row.access_label}</span><h2>Vòng của {row.wearer_name}</h2><p>{row.product.name} · Chủ tài khoản: {row.owner.name}</p></div><form onSubmit={prepare}>{!row.admin_locked ? <label>Lý do khóa<textarea name="reason" rows="2" maxLength={500} required placeholder="Nêu lý do tạm dừng truy cập để chủ vòng biết…" /></label> : <p className="assigned-lock-reason"><strong>Lý do khóa:</strong> {row.lock_reason || 'Chưa có thông tin'}</p>}<button className={`button ${row.admin_locked ? 'secondary' : 'danger'}`} disabled={busy || resource.loading}><Icon name={row.admin_locked ? 'unlock' : 'lock'} size={18} />{row.admin_locked ? 'Gỡ khóa của quản lý' : 'Khóa vòng'}</button></form></section>
      <div className="assigned-detail-grid"><section className="panel assigned-facts"><h2>Tài khoản & người đeo</h2><dl><div><dt>Chủ tài khoản</dt><dd>{row.owner.name}</dd></div><div><dt>Mã tài khoản</dt><dd>#{row.owner.id}</dd></div><div><dt>Số điện thoại</dt><dd><a href={`tel:${row.owner.phone}`}>{row.owner.phone}</a></dd></div><div><dt>Trạng thái tài khoản</dt><dd>{row.owner.locked ? 'Bị khóa' : 'Đang hoạt động'}</dd></div><div><dt>Người đeo</dt><dd>{row.wearer_name}</dd></div><div><dt>Mẫu vòng</dt><dd>{row.product.name}</dd></div></dl><a className="text-button" href={`#/users?${new URLSearchParams({ q: row.owner.phone })}`}>Quản lý tài khoản này</a></section>
        <section className="panel assigned-facts"><h2>Thời hạn & chia sẻ</h2><UsageCountdown endDate={row.end_date} /><dl><div><dt>Bắt đầu</dt><dd>{row.start_date ? dateTime(row.start_date) : 'Chưa có ngày bắt đầu'}</dd></div><div><dt>Hết hạn</dt><dd>{row.end_date ? dateTime(row.end_date) : 'Chưa có ngày hết hạn'}</dd></div><div><dt>Lựa chọn của chủ vòng</dt><dd>{row.sharing_requested ? 'Bật chia sẻ' : 'Tắt chia sẻ'}</dd></div><div><dt>Liên kết hiện tại</dt><dd>{row.public_accessible ? 'Truy cập được' : 'Đang bị chặn'}</dd></div><div><dt>Cập nhật khóa gần nhất</dt><dd>{row.lock_changed_at ? dateTime(row.lock_changed_at) : 'Chưa có thay đổi'}</dd></div><div><dt>Người cập nhật khóa</dt><dd>{row.lock_changed_by || 'Chưa có thông tin'}</dd></div></dl><p className="assigned-explainer">Khóa của quản lý chặn liên kết, không thay token, thời hạn hoặc hồ sơ. Gia hạn không tự gỡ khóa này. Khi gỡ khóa, chủ vòng vẫn cần còn hạn và cho phép chia sẻ.</p></section>
      </div>
      <nav className="assigned-related" aria-label="Thông tin liên quan đến vòng">{row.order_id ? <a className="button secondary" href={`#/manage-order/${row.order_id}`}><Icon name="orders" size={18} />Đơn mua #{row.order_id} & QR</a> : null}<a className="button secondary" href={`#/medical-reviews?${new URLSearchParams({ q: `#${row.id}`, status: 'all' })}`}><Icon name="check" size={18} />Duyệt hồ sơ của vòng</a><button className="text-button" onClick={resource.reload}>Làm mới thông tin</button></nav>
    </> : null}
    {pending ? <Confirm title={pending.locked ? 'Khóa vòng của người dùng?' : 'Gỡ khóa của quản lý?'} danger={pending.locked} busy={busy} error={error} onClose={() => setPending(null)} onConfirm={save}>Vòng #{id} của {row.wearer_name}. {pending.locked ? `Liên kết QR/NFC sẽ bị chặn. Lý do: ${pending.reason}` : 'Gỡ khóa này không gia hạn hay tự bật chia sẻ. Liên kết chỉ truy cập được khi các điều kiện còn lại hợp lệ.'}</Confirm> : null}
  </>
}

export default function AssignedBracelets({ query = '' }) {
  const params = new URLSearchParams(query)
  const id = params.get('id')
  const list = new URLSearchParams(params)
  list.delete('id')
  const resource = useResource(id ? null : `/admin/usages?${list}`)
  function search(event) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const next = new URLSearchParams(list)
    next.delete('page')
    next.set('q', String(fields.get('q') || '').trim())
    next.set('status', String(fields.get('status') || 'all'))
    window.location.assign(`#/assigned-bracelets?${next}`)
  }
  if (id) return <AssignedDetail key={id} id={id} back={`#/assigned-bracelets?${list}`} />
  return <><div className="page-heading"><div><h1>Vòng của người dùng</h1><p>Vòng đã cấp, người đeo, thời hạn và quyền truy cập QR/NFC.</p></div><button className="button secondary" onClick={resource.reload}>Làm mới</button></div>
    <form className="transaction-filters" role="search" aria-label="Tìm vòng đã cấp" key={query} onSubmit={search}><label className="transaction-search">Tìm kiếm<input name="q" type="search" maxLength={100} defaultValue={params.get('q') || ''} placeholder="Người dùng, người đeo, SĐT, mẫu hoặc #mã vòng…" /></label><label>Trạng thái<select name="status" defaultValue={params.get('status') || 'all'} onChange={(event) => event.currentTarget.form.requestSubmit()}><option value="all">Tất cả vòng</option><option value="active">Còn hạn, đủ điều kiện</option><option value="admin_locked">Quản lý đã khóa</option><option value="expired">Đã hết hạn</option><option value="expiring">Còn tối đa 15 ngày</option><option value="account_locked">Tài khoản bị khóa</option><option value="undated">Chưa đủ thời hạn</option></select></label><button className="button">Tìm kiếm</button><a className="text-button" href="#/assigned-bracelets">Xóa bộ lọc</a></form>
    {params.get('user_id') ? <p className="transaction-result">Đang xem vòng của tài khoản #{params.get('user_id')}. <a href="#/assigned-bracelets">Xem mọi tài khoản</a></p> : null}
    <Notice message={resource.error} retry={resource.reload} />{resource.loading ? <Loading /> : resource.data?.items.length ? <><p className="transaction-result" role="status">{resource.data.total} vòng phù hợp</p><div className="assigned-list">{resource.data.items.map((row) => { const next = new URLSearchParams(list); next.set('id', row.id); return <a className="assigned-card" href={`#/assigned-bracelets?${next}`} key={row.id}><div><h2>Vòng #{row.id} · {row.wearer_name}</h2><p>{row.owner.name} · {row.owner.phone}</p><span>{row.product.name}</span></div><div><span className={`order-status order-status-${statusClass(row)}`}>{row.access_label}</span><p>{row.end_date ? `Hết hạn ${dateTime(row.end_date)}` : 'Chưa có ngày hết hạn'}</p><small>{row.remaining_days === null ? 'Chưa xác định thời gian' : `Còn ${row.remaining_days} ngày`}</small></div><Icon name="arrow" size={20} /></a> })}</div><Pagination data={resource.data} onChange={(page) => { const next = new URLSearchParams(list); next.set('page', page); window.location.hash = `/assigned-bracelets?${next}` }} /></> : !resource.error ? <section className="panel"><Empty title="Không có vòng phù hợp">Thử từ khóa khác hoặc thay đổi bộ lọc. Vòng mới xuất hiện sau khi đơn hàng được xác nhận đã giao.</Empty></section> : null}
  </>
}
