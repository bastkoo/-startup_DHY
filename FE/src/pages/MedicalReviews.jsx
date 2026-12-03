import { useEffect, useState } from 'react'
import { api } from '../api'
import { date } from '../format'
import Icon from '../components/Icon'
import { Confirm, Empty, Loading, Notice, Pagination } from '../components/UI'
import useResource from '../hooks/useResource'

const sections = [['blood-groups', 'Nhóm máu', 'droplet'], ['conditions', 'Tiền sử bệnh & dị ứng', 'heart'], ['medications', 'Thuốc đang dùng', 'medication']]

function ReviewDetail({ section, id, back }) {
  const resource = useResource(`/admin/medical-reviews/${section}/${id}`, 0, { keepPreviousData: true })
  const [pending, setPending] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [imageFailed, setImageFailed] = useState(false)
  const row = resource.data
  useEffect(() => { window.scrollTo({ top: 0, behavior: 'instant' }) }, [id, section])
  async function save() {
    setBusy(true); setError('')
    try {
      await api(`/admin/medical-reviews/${section}/${id}`, { method: 'PUT', data: { approved: pending, version: row.version } })
      setMessage(pending ? 'Đã duyệt thông tin hồ sơ.' : 'Đã bỏ duyệt. Thông tin trở lại trạng thái chờ duyệt.')
      setPending(null); resource.reload()
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }
  return <><div className="page-heading"><div><h1>Duyệt thông tin hồ sơ</h1><p>{sections.find(([key]) => key === section)?.[1]}</p></div><a className="button secondary" href={back}>Về danh sách</a></div><Notice message={resource.error} retry={resource.reload} />{message ? <p className="notice success" role="status">{message}</p> : null}
    {!row && resource.loading ? <Loading /> : row ? <>
      <section className="panel review-action-bar"><div><span className={`order-status order-status-${row.approved ? 1 : 0}`}>{row.approved ? 'Đã duyệt' : 'Chờ duyệt'}</span><p>Vòng #{row.usage_id} · {row.wearer_name}</p></div><button className={`button ${row.approved ? 'secondary' : ''}`} disabled={busy || resource.loading} onClick={() => { setError(''); setPending(!row.approved) }}>{row.approved ? 'Bỏ duyệt' : 'Duyệt thông tin'}</button></section>
      <div className="review-detail-grid"><section className="panel review-content"><h2>{row.name}</h2>{row.priority ? <p className="review-priority"><Icon name="alert" size={18} />Thông tin ưu tiên khi hỗ trợ người đeo</p> : null}<dl><div><dt>Người đeo</dt><dd>{row.wearer_name}</dd></div><div><dt>Mã vòng</dt><dd>#{row.usage_id}</dd></div>{section === 'medications' ? <><div><dt>Bắt đầu dùng</dt><dd>{date(row.start_date)}</dd></div><div><dt>Kết thúc</dt><dd>{row.end_date ? date(row.end_date) : 'Chưa có ngày kết thúc'}</dd></div></> : null}</dl><h3>Ghi chú của người cung cấp</h3><p className="preserve-lines">{row.description || 'Không có ghi chú.'}</p><p className="review-help">Duyệt xác nhận quản lý đã kiểm tra thông tin này. Nếu người dùng chỉnh sửa, mục sẽ tự trở về chờ duyệt. Việc duyệt không bật chia sẻ công khai.</p></section>
        <section className="panel review-proof"><h2>Ảnh minh chứng riêng tư</h2>{row.image_url ? <>{!imageFailed ? <img key={row.image_url} src={row.image_url} alt="Ảnh minh chứng do chủ vòng cung cấp" referrerPolicy="no-referrer" onError={() => setImageFailed(true)} /> : <p className="danger-text">Không tải được ảnh minh chứng. Liên kết có thể hết hạn; hãy tải lại hồ sơ.</p>}<a className="button secondary" href={row.image_url} target="_blank" rel="noreferrer">Mở ảnh minh chứng</a></> : <Empty title="Chưa có ảnh minh chứng">Người dùng chưa cung cấp ảnh hoặc ảnh cũ không có liên kết xem riêng tư.</Empty>}<button className="text-button" onClick={() => { setImageFailed(false); resource.reload() }}>Tải lại hồ sơ và ảnh</button><p>Ảnh dùng liên kết có thời hạn, chỉ phục vụ kiểm tra hồ sơ. Không xuất hiện trên trang quét công khai.</p></section>
      </div>
    </> : null}{pending !== null ? <Confirm title={pending ? 'Duyệt thông tin hồ sơ?' : 'Bỏ duyệt thông tin?'} busy={busy} error={error} danger={!pending} onClose={() => setPending(null)} onConfirm={save}>{pending ? 'Xác nhận bạn đã kiểm tra nội dung và minh chứng được cung cấp cho đúng người đeo của vòng này.' : 'Thông tin sẽ được đánh dấu chờ duyệt. Nội dung hồ sơ được giữ nguyên.'}</Confirm> : null}</>
}

export default function MedicalReviews({ query = '' }) {
  const params = new URLSearchParams(query)
  const section = params.get('section') || 'blood-groups'
  const record = params.get('record')
  const listParams = new URLSearchParams(params)
  listParams.delete('record')
  const resource = useResource(record ? null : `/admin/medical-reviews?${listParams}`)
  function handleSearch(event) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const values = { q: String(fields.get('q') || '').trim(), status: String(fields.get('status')) }
    const next = new URLSearchParams(listParams)
    next.delete('page')
    for (const [key, value] of Object.entries(values)) { if (value) next.set(key, value); else next.delete(key) }
    window.location.assign(`#/medical-reviews?${next}`)
  }
  if (record) return <ReviewDetail key={`${section}-${record}`} section={section} id={record} back={`#/medical-reviews?${listParams}`} />
  return <><div className="page-heading"><div><h1>Duyệt hồ sơ người đeo</h1><p>Kiểm tra nhóm máu, tiền sử bệnh/dị ứng và thuốc đang dùng.</p></div><button className="button secondary" onClick={resource.reload}>Làm mới</button></div>
    <nav className="review-categories" aria-label="Loại thông tin cần duyệt">{sections.map(([key, label, icon]) => <a key={key} href={`#/medical-reviews?section=${key}&status=${params.get('status') || 'pending'}`} className={section === key ? 'active' : ''} aria-current={section === key ? 'page' : undefined}><Icon name={icon} size={20} /><span>{label}</span>{resource.data ? <small>{resource.data.pending_counts[key]} chờ duyệt</small> : null}</a>)}</nav>
    <form className="transaction-filters" key={query} onSubmit={handleSearch} role="search" aria-label="Tìm kiếm hồ sơ chờ duyệt"><label className="transaction-search">Người đeo hoặc mã vòng<input name="q" type="search" maxLength={100} defaultValue={params.get('q') || ''} placeholder="Tên người đeo hoặc #mã vòng…" /></label><label>Trạng thái<select name="status" defaultValue={params.get('status') || 'pending'} onChange={(event) => event.currentTarget.form.requestSubmit()}><option value="pending">Chờ duyệt</option><option value="approved">Đã duyệt</option><option value="all">Tất cả</option></select></label><button className="button">Tìm kiếm</button></form>
    <Notice message={resource.error} retry={resource.reload} />{resource.loading ? <Loading /> : resource.data?.items.length ? <><p className="transaction-result" role="status">{resource.data.total} mục phù hợp</p><div className="review-list">{resource.data.items.map((row) => { const next = new URLSearchParams(listParams); next.set('record', row.id); return <a className="review-list-item" key={row.id} href={`#/medical-reviews?${next}`}><div><h2>{row.name}</h2><p>{row.wearer_name} · Vòng #{row.usage_id}</p></div><span className={`order-status order-status-${row.approved ? 1 : 0}`}>{row.approved ? 'Đã duyệt' : 'Chờ duyệt'}</span><Icon name="arrow" size={20} /></a> })}</div><Pagination data={resource.data} onChange={(page) => { const next = new URLSearchParams(listParams); next.set('page', page); window.location.hash = `/medical-reviews?${next}` }} /></> : !resource.error ? <section className="panel"><Empty title="Không có hồ sơ phù hợp">Thử thay đổi loại thông tin hoặc bộ lọc trạng thái.</Empty></section> : null}
  </>
}
