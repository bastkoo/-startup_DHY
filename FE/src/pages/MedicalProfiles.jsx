import { useEffect, useState } from 'react'
import AccountNav from '../components/AccountNav'
import Icon from '../components/Icon'
import MedicalImageUpload from '../components/MedicalImageUpload'
import { Confirm, Empty, Loading, Notice } from '../components/UI'
import useAction from '../hooks/useAction'
import useResource from '../hooks/useResource'
import { date } from '../format'
import UsageCountdown from '../components/UsageCountdown'
import UsageSharing from '../components/UsageSharing'
import { RenewalCheckout } from './Renewals'
import useClock from '../hooks/useClock'
import { usageTime } from '../usageTime'

const sections = [['contacts', 'Liên hệ khẩn cấp'], ['conditions', 'Tiền sử bệnh & dị ứng'], ['medications', 'Thuốc đang dùng'], ['blood-groups', 'Nhóm máu']]

function RecordForm({ item, section, usageId, onClose, onSaved }) {
  const action = useAction()
  const [uploading, setUploading] = useState(false)
  const [image, setImage] = useState({ reference: item?.image_ref || '', url: item?.image_url || '' })
  async function save(event) {
    event.preventDefault()
    if (uploading) return
    const values = Object.fromEntries(new FormData(event.currentTarget))
    const data = { ...values, priority: values.priority === 'on', image_ref: image.reference }
    const result = await action.run(`/account/usages/${usageId}/${section}${item?.id ? `/${item.id}` : ''}`, { method: item?.id ? 'PUT' : 'POST', data })
    if (result) onSaved()
  }
  return <section className="panel account-form-panel"><h2>{item?.id ? 'Chỉnh sửa thông tin' : 'Thêm thông tin'}</h2><form onSubmit={save}><div className="form-grid">
    {section === 'blood-groups' ? <label>Nhóm máu<select name="name" defaultValue={item?.name || ''} required><option value="">Chọn nhóm máu</option>{['A', 'B', 'AB', 'O', 'A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((group) => <option key={group}>{group}</option>)}</select></label> : <label className="full">{section === 'contacts' ? 'Họ tên người liên hệ' : section === 'conditions' ? 'Tên bệnh hoặc dị ứng' : 'Tên thuốc'}<input name="name" defaultValue={item?.name || ''} maxLength={255} required autoComplete="off" /></label>}
    {section === 'contacts' ? <><label>Số điện thoại<input name="phone" type="tel" inputMode="tel" maxLength={20} required defaultValue={item?.phone || ''} autoComplete="off" /></label><label>Mối quan hệ<input name="relationship" maxLength={100} required defaultValue={item?.relationship || ''} placeholder="Ví dụ: Bố, mẹ, người giám hộ…" autoComplete="off" /></label></> : <>
      {section !== 'blood-groups' ? <label className="full">Ghi chú<textarea name="description" rows="3" maxLength={10000} defaultValue={item?.description || ''} /></label> : null}
      {section === 'medications' ? <><label>Ngày bắt đầu<input type="date" name="start_date" defaultValue={item?.start_date || ''} required /></label><label>Ngày kết thúc (nếu có)<input type="date" name="end_date" defaultValue={item?.end_date || ''} /></label></> : null}
      {section === 'conditions' ? <label className="checkbox-label full"><input type="checkbox" name="priority" defaultChecked={item?.priority || false} />Thông tin cần ưu tiên lưu ý</label> : null}
      <MedicalImageUpload usageId={usageId} value={image} onChange={setImage} onBusyChange={setUploading} disabled={action.busy} />
    </>}
    </div><Notice message={action.error} /><div className="form-actions"><button className="button secondary" type="button" disabled={action.busy || uploading} onClick={onClose}>Hủy</button><button className="button" disabled={action.busy || uploading}>{uploading ? 'Đang tải ảnh…' : action.busy ? 'Đang lưu…' : 'Lưu thông tin'}</button></div></form></section>
}

function UsageDetails({ usage, onUsageChange }) {
  const [section, setSection] = useState('contacts')
  const [editing, setEditing] = useState(null)
  const [deleting, setDeleting] = useState(null)
  const records = useResource(`/account/usages/${usage.id}/${section}`)
  const action = useAction()
  const wearerAction = useAction()
  async function rename(event) {
    event.preventDefault()
    if (await wearerAction.run(`/account/usages/${usage.id}`, { method: 'PUT', data: { wearer_name: new FormData(event.currentTarget).get('wearer_name') } })) onUsageChange()
  }
  async function remove() {
    if (await action.run(`/account/usages/${usage.id}/${section}/${deleting.id}`, { method: 'DELETE' })) { setDeleting(null); records.reload() }
  }
  return <div className="bracelet-workspace">
    {usage.admin_locked ? <div className="usage-admin-lock" role="status"><strong>Vòng đang bị quản lý khóa.</strong><p>{usage.admin_lock_reason || 'Vui lòng liên hệ quản lý để kiểm tra.'}</p><p>Bạn vẫn có thể cập nhật hồ sơ riêng khi còn hạn. Bật chia sẻ hay gia hạn không tự gỡ khóa của quản lý.</p></div> : null}
    <section className="bracelet-overview"><div className="bracelet-overview-title"><Icon name="bracelet" size={30} /><div><h2>{usage.product_name}</h2><p>Vòng #{usage.id} · Hồ sơ riêng của {usage.wearer_name}</p></div></div>
      <div className="bracelet-term"><UsageCountdown endDate={usage.end_date} /><dl><div><dt>Bắt đầu sử dụng</dt><dd>{usage.start_date ? date(usage.start_date) : 'Chưa có thông tin'}</dd></div><div><dt>Ngày hết hạn</dt><dd>{usage.end_date ? date(usage.end_date) : 'Chưa có thông tin'}</dd></div></dl></div>
      <form className="wearer-edit" onSubmit={rename}><label>Tên người đeo<input name="wearer_name" defaultValue={usage.wearer_name} maxLength={255} required /></label><button className="button secondary" disabled={wearerAction.busy}>{wearerAction.busy ? 'Đang lưu…' : 'Lưu tên'}</button></form><Notice message={wearerAction.error} />
    </section>
    <UsageSharing usageId={usage.id} adminLocked={usage.admin_locked} />
    <section className="bracelet-records"><div className="usage-section-heading"><Icon name="heart" /><div><h2>Hồ sơ người đeo</h2><p>Chỉnh sửa từng mục để thông tin luôn được cập nhật.</p></div></div>
      <nav className="profile-sections" aria-label="Thông tin người đeo">{sections.map(([key, label]) => <button key={key} className={section === key ? 'active' : ''} aria-pressed={section === key} onClick={() => { setSection(key); setEditing(null) }}>{label}</button>)}</nav>
      <div className="profile-toolbar"><h3>{sections.find(([key]) => key === section)[1]}</h3><div><button className="text-button" onClick={records.reload}>Làm mới</button><button className="button" onClick={() => setEditing({})}><Icon name="plus" />Thêm thông tin</button></div></div>
      {section === 'conditions' ? <p className="record-sharing-hint">Chỉ những mục được đánh dấu “Thông tin cần ưu tiên lưu ý” xuất hiện trên trang chia sẻ khi bạn bật chia sẻ.</p> : null}
      {editing ? <RecordForm key={`${section}-${editing.id || 'new'}`} item={editing} section={section} usageId={usage.id} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); records.reload() }} /> : null}
      <Notice message={records.error} retry={records.reload} />
      {records.loading ? <Loading /> : records.data?.length ? <div className="bracelet-record-list">{records.data.map((record) => <article className="bracelet-record" key={record.id}><div><h3>{record.name}</h3>{section === 'contacts' ? <><p>{record.relationship}</p><a href={`tel:${record.phone}`}>{record.phone}</a></> : <><p className="preserve-lines">{record.description}</p>{section === 'medications' ? <p>{date(record.start_date)}{record.end_date ? ` – ${date(record.end_date)}` : ' · Đang sử dụng'}</p> : null}{record.priority ? <span className="status">Ưu tiên lưu ý</span> : null}<p className="record-verification">{record.verified ? 'Đã được quản lý duyệt' : 'Thông tin chưa duyệt'}</p>{record.image_url ? <a href={record.image_url} target="_blank" rel="noreferrer" className="medical-image-link">Xem ảnh minh chứng riêng tư</a> : null}</>}</div><div className="row-actions"><button className="text-button" onClick={() => setEditing(record)}>Sửa</button><button className="icon-button danger-text" aria-label={`Xóa ${record.name}`} onClick={() => setDeleting(record)}><Icon name="trash" size={18} /></button></div></article>)}</div> : !records.error ? <Empty title="Chưa có thông tin trong mục này">Thêm thông tin cho riêng người đeo của vòng đang chọn.</Empty> : null}
    </section>
    {deleting ? <Confirm title="Xóa thông tin hồ sơ?" onClose={() => setDeleting(null)} onConfirm={remove} busy={action.busy} error={action.error}>{deleting.name} sẽ bị xóa khỏi hồ sơ vòng này.</Confirm> : null}
  </div>
}

export default function MedicalProfiles({ query = '' }) {
  const usages = useResource('/account/usages', 0, { keepPreviousData: true })
  const { reload } = usages
  useEffect(() => {
    const refresh = () => { if (document.visibilityState === 'visible') reload() }
    const timer = window.setInterval(refresh, 60000)
    window.addEventListener('focus', refresh)
    document.addEventListener('visibilitychange', refresh)
    return () => { window.clearInterval(timer); window.removeEventListener('focus', refresh); document.removeEventListener('visibilitychange', refresh) }
  }, [reload])
  const params = new URLSearchParams(query)
  const selected = params.get('usage')
  const renewing = params.get('renew') === '1'
  const now = useClock()
  const usage = usages.data?.find((row) => String(row.id) === selected)
  const expired = usage && (usage.expired || usageTime(usage.end_date, now).state === 'expired')
  return <div className="store-container customer-page bracelet-page">
    <div className="page-heading"><div><h1>{selected ? renewing ? 'Gia hạn vòng' : 'Cấu hình vòng' : 'Vòng - người đeo'}</h1><p>{selected ? 'Quản lý trạng thái, liên kết và hồ sơ riêng của người đeo.' : 'Chọn một vòng để mở phần cấu hình và hồ sơ người đeo.'}</p></div>{selected ? <a className="button secondary" href="#/my-bracelets">Về danh sách vòng</a> : <button className="button secondary" onClick={usages.reload}>Làm mới</button>}</div>
    <AccountNav active="my-bracelets" /><Notice message={usages.error} retry={usages.reload} />
    {selected ? usage ? renewing ? <RenewalCheckout usage={usage} /> : expired ? <section className="panel expired-usage"><Icon name="lock" size={28} /><h2>Vòng của {usage.wearer_name} đã hết hạn</h2><p>Vòng tự khóa khi hết hạn. Gia hạn thành công để mở lại vòng và cấu hình hồ sơ.</p><a className="button" href={`#/my-bracelets?usage=${usage.id}&renew=1`}>Gia hạn thêm</a></section> : <UsageDetails key={usage.id} usage={usage} onUsageChange={usages.reload} /> : usages.loading ? <Loading /> : !usages.error ? <Empty title="Không tìm thấy vòng" action={<a className="button secondary" href="#/my-bracelets">Về danh sách vòng</a>}>Vòng này không thuộc tài khoản hoặc không còn khả dụng.</Empty> : null
      : usages.data?.length ? <div className="wearer-card-grid">{usages.data.map((row) => {
        const time = usageTime(row.end_date, now)
        const locked = row.expired || time.state === 'expired'
        const content = <><div className="wearer-card-top"><Icon name="bracelet" size={30} /><Icon name={locked || row.admin_locked ? 'lock' : 'settings'} size={21} /></div><h2>Vòng của {row.wearer_name}</h2><p className={locked || time.state === 'expiring' ? 'danger-text' : ''}>{locked ? 'Đã hết hạn · Vòng tự khóa' : time.label}</p>{row.admin_locked ? <p className="danger-text">Quản lý đã khóa vòng</p> : null}</>
        return <article className="wearer-card" key={row.id}>
          {locked ? <div className="wearer-card-config">{content}</div> : <a className="wearer-card-config" href={`#/my-bracelets?usage=${row.id}`} aria-label={`Cấu hình vòng của ${row.wearer_name}, mã vòng ${row.id}`}>{content}</a>}
          <a className="button secondary wearer-renew-button" href={`#/my-bracelets?usage=${row.id}&renew=1`}><Icon name="renewal" size={18} />Gia hạn thêm</a>
        </article>
      })}</div> : usages.loading ? <Loading /> : !usages.error ? <section className="panel"><Empty title="Bạn chưa có vòng được cấp" action={<a className="button secondary" href="#/home?section=products">Xem các mẫu vòng</a>}>Vòng sẽ xuất hiện tại đây sau khi quản lý xác nhận giao hàng thành công.</Empty></section> : null}
  </div>
}
