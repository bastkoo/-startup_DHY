import { useState } from 'react'
import AccountNav from '../components/AccountNav'
import Icon from '../components/Icon'
import MedicalImageUpload from '../components/MedicalImageUpload'
import { Confirm, Empty, Loading, Notice } from '../components/UI'
import useAction from '../hooks/useAction'
import useResource from '../hooks/useResource'
import { date } from '../format'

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
  return <><section className="wearer-summary"><div><h2>{usage.product_name}</h2><p>{usage.start_date ? `Bắt đầu ${date(usage.start_date)}` : 'Chưa có ngày bắt đầu'}{usage.end_date ? ` · Hết hạn ${date(usage.end_date)}` : ''}</p></div><form onSubmit={rename}><label>Tên người đeo<input name="wearer_name" defaultValue={usage.wearer_name} maxLength={255} required /></label><button className="button secondary" disabled={wearerAction.busy}>{wearerAction.busy ? 'Đang lưu…' : 'Lưu tên'}</button></form></section><Notice message={wearerAction.error} />{wearerAction.message ? <p className="success-text" role="status">{wearerAction.message}</p> : null}<nav className="profile-sections" aria-label="Thông tin người đeo">{sections.map(([key, label]) => <button key={key} className={section === key ? 'active' : ''} aria-pressed={section === key} onClick={() => { setSection(key); setEditing(null) }}>{label}</button>)}</nav><div className="profile-toolbar"><h2>{sections.find(([key]) => key === section)[1]}</h2><div><button className="text-button" onClick={records.reload}>Làm mới</button><button className="button" onClick={() => setEditing({})}><Icon name="plus" />Thêm thông tin</button></div></div>{editing ? <RecordForm key={`${section}-${editing.id || 'new'}`} item={editing} section={section} usageId={usage.id} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); records.reload() }} /> : null}<Notice message={records.error} retry={records.reload} />{records.loading ? <Loading /> : records.data?.length ? <div className="medical-record-list">{records.data.map((record) => <article className="panel medical-record" key={record.id}><div><h3>{record.name}</h3>{section === 'contacts' ? <><p>{record.relationship}</p><a href={`tel:${record.phone}`}>{record.phone}</a></> : <><p className="preserve-lines">{record.description}</p>{section === 'medications' ? <p>{date(record.start_date)}{record.end_date ? ` – ${date(record.end_date)}` : ' · Đang sử dụng'}</p> : null}{record.priority ? <span className="status">Cần lưu ý</span> : null}{record.image_url ? <a href={record.image_url} target="_blank" rel="noreferrer" className="medical-image-link">Xem ảnh minh chứng</a> : null}</>}</div><div className="row-actions"><button className="text-button" onClick={() => setEditing(record)}>Sửa</button><button className="icon-button danger-text" aria-label={`Xóa ${record.name}`} onClick={() => setDeleting(record)}><Icon name="trash" size={18} /></button></div></article>)}</div> : !records.error ? <section className="panel"><Empty title="Chưa có thông tin trong mục này">Thêm thông tin cho riêng người đeo của vòng đang chọn.</Empty></section> : null}{deleting ? <Confirm title="Xóa thông tin hồ sơ?" onClose={() => setDeleting(null)} onConfirm={remove} busy={action.busy} error={action.error}>{deleting.name} sẽ bị xóa khỏi hồ sơ vòng này.</Confirm> : null}</>
}

export default function MedicalProfiles() {
  const usages = useResource('/account/usages')
  const [selected, setSelected] = useState('')
  const usage = usages.data?.find((row) => String(row.id) === selected) || usages.data?.[0]
  return <div className="store-container customer-page"><div className="page-heading"><div><h1>Vòng & hồ sơ người đeo</h1><p>Thông tin được lưu riêng cho từng vòng bạn đang sở hữu.</p></div></div><AccountNav active="my-bracelets" /><Notice message={usages.error} retry={usages.reload} />{usages.loading ? <Loading /> : usages.data?.length ? <><label className="usage-picker">Chọn vòng / người đeo<select value={usage?.id || ''} onChange={(e) => setSelected(e.target.value)}>{usages.data.map((row) => <option value={row.id} key={row.id}>{row.wearer_name} — {row.product_name}</option>)}</select></label><UsageDetails key={usage.id} usage={usage} onUsageChange={usages.reload} /></> : !usages.error ? <section className="panel"><Empty title="Bạn chưa có vòng được cấp" action={<a className="button secondary" href="#/home?section=products">Xem các mẫu vòng</a>}>Khi vòng được gắn với tài khoản, bạn có thể thêm liên hệ khẩn cấp và hồ sơ người đeo tại đây.</Empty></section> : null}</div>
}
