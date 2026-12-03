import { useState } from 'react'
import useResource from '../hooks/useResource'
import useAction from '../hooks/useAction'
import { Confirm, Empty, Loading, Notice, Pagination } from '../components/UI'
import Icon from '../components/Icon'
import { date } from '../format'

function PromotionForm({ item, onClose, onSaved }) {
  const [tiers, setTiers] = useState((item?.tiers || [{ min_quantity: 2, percent: 5 }]).map((tier) => ({ ...tier, key: crypto.randomUUID() })))
  const action = useAction()
  function change(index, key, value) { setTiers((rows) => rows.map((row, current) => current === index ? { ...row, [key]: value } : row)) }
  async function save(event) {
    event.preventDefault()
    const values = Object.fromEntries(new FormData(event.currentTarget))
    const data = { name: values.name, start_date: values.start_date, end_date: values.end_date, enabled: values.enabled === 'on', tiers: tiers.map((row) => ({ min_quantity: Number(row.min_quantity), percent: Number(row.percent) })) }
    if (await action.run(`/admin/promotions${item?.id ? `/${item.id}` : ''}`, { method: item?.id ? 'PUT' : 'POST', data })) onSaved()
  }
  return <section className="panel account-form-panel"><h2>{item?.id ? 'Chỉnh sửa chương trình' : 'Thêm chương trình giảm giá'}</h2><form onSubmit={save}><div className="form-grid"><label className="full">Tên chương trình<input name="name" defaultValue={item?.name || ''} required maxLength={255} autoComplete="off" /></label><label>Ngày bắt đầu<input name="start_date" type="date" defaultValue={item?.start_date || ''} required /></label><label>Ngày kết thúc<input name="end_date" type="date" defaultValue={item?.end_date || ''} required /></label><label className="checkbox-label full"><input name="enabled" type="checkbox" defaultChecked={item?.enabled ?? true} />Bật chương trình trong khoảng thời gian đã chọn</label></div><div className="tier-heading"><h3>Các mức giảm theo số lượng</h3><button className="text-button" type="button" disabled={tiers.length >= 30} onClick={() => setTiers([...tiers, { key: crypto.randomUUID(), min_quantity: '', percent: '' }])}><Icon name="plus" size={18} />Thêm mức giảm</button></div>{tiers.map((tier, index) => <div className="discount-tier" key={tier.key}><label>Mua từ (vòng)<input name={`quantity-${index}`} type="number" min="1" max="99900" step="1" required value={tier.min_quantity} onChange={(e) => change(index, 'min_quantity', e.target.value)} /></label><label>Giảm (%)<input name={`percent-${index}`} type="number" min="0.01" max="100" step="0.01" required value={tier.percent} onChange={(e) => change(index, 'percent', e.target.value)} /></label><button className="icon-button danger-text" type="button" disabled={tiers.length === 1} aria-label={`Xóa mức giảm ${index + 1}`} onClick={() => setTiers(tiers.filter((_, current) => current !== index))}><Icon name="trash" size={18} /></button></div>)}<p className="form-help">Áp dụng theo tổng số vòng trong giỏ, kể cả nhiều mẫu khác nhau. Chọn một mức giảm cao nhất trong các chương trình còn hiệu lực; không cộng dồn. Ngày bắt đầu và kết thúc đều được tính theo giờ Việt Nam.</p><Notice message={action.error} /><div className="form-actions"><button type="button" className="button secondary" disabled={action.busy} onClick={onClose}>Hủy</button><button className="button" disabled={action.busy}>{action.busy ? 'Đang lưu…' : 'Lưu chương trình'}</button></div></form></section>
}

export default function Promotions({ query }) {
  const page = new URLSearchParams(query).get('page') || '1'
  const programs = useResource(`/admin/promotions?page=${page}`)
  const [editing, setEditing] = useState(null)
  const [deleting, setDeleting] = useState(null)
  const [success, setSuccess] = useState('')
  const action = useAction()
  async function remove() {
    if (await action.run(`/admin/promotions/${deleting.id}`, { method: 'DELETE' })) {
      setDeleting(null); setSuccess('Đã xóa chương trình.')
      if (programs.data.items.length === 1 && Number(page) > 1) window.location.hash = `/promotions?page=${Number(page) - 1}`
      else programs.reload()
    }
  }
  return <><div className="page-heading"><div><h1>Chương trình giảm giá</h1><p>Thiết lập ưu đãi theo số lượng mua và thời gian áp dụng.</p></div><button className="button" onClick={() => setEditing({})}><Icon name="plus" />Thêm chương trình</button></div>{success ? <p className="notice success" role="status">{success}</p> : null}{editing ? <PromotionForm key={editing.id || 'new'} item={editing} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); programs.reload(); setSuccess('Đã lưu chương trình giảm giá.') }} /> : null}<Notice message={programs.error} retry={programs.reload} />{programs.loading ? <Loading /> : programs.data?.items.length ? <section className="panel"><div className="table-scroll" tabIndex={0} aria-label="Chương trình giảm giá"><table><thead><tr><th>Chương trình</th><th>Thời gian</th><th>Mức giảm</th><th>Trạng thái</th><th className="actions-header">Thao tác</th></tr></thead><tbody>{programs.data.items.map((program) => <tr key={program.id}><td><strong>{program.name}</strong></td><td>{date(program.start_date)} – {date(program.end_date)}</td><td>{program.tiers.map((tier) => <div key={tier.min_quantity}>Từ {tier.min_quantity} vòng: giảm {tier.percent}%</div>)}</td><td><span className={`status ${!program.enabled ? 'locked' : ''}`}>{!program.enabled ? 'Đã tắt' : program.active ? 'Đang áp dụng' : 'Ngoài thời gian áp dụng'}</span></td><td><div className="row-actions"><button className="icon-button" aria-label={`Sửa ${program.name}`} onClick={() => setEditing(program)}><Icon name="edit" size={18} /></button><button className="icon-button danger-text" aria-label={`Xóa ${program.name}`} onClick={() => setDeleting(program)}><Icon name="trash" size={18} /></button></div></td></tr>)}</tbody></table></div><Pagination data={programs.data} onChange={(next) => { window.location.hash = `/promotions?page=${next}` }} /></section> : !programs.error ? <section className="panel"><Empty title="Chưa có chương trình giảm giá">Thêm chương trình và cấu hình các mức giảm để giỏ hàng tự tính ưu đãi.</Empty></section> : null}{deleting ? <Confirm title="Xóa chương trình giảm giá?" onClose={() => setDeleting(null)} onConfirm={remove} busy={action.busy} error={action.error}>{deleting.name} sẽ ngừng áp dụng trong các giỏ hàng. Tổng tiền sẽ được tính lại.</Confirm> : null}</>
}
