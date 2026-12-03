import { useRef, useState } from 'react'
import { api } from '../api'
import { Notice } from './UI'
import Icon from './Icon'

export default function MedicalImageUpload({ usageId, value, onChange, onBusyChange, disabled }) {
  const input = useRef(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function upload(event) {
    const file = event.target.files[0]
    event.target.value = ''
    if (!file) return
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type) || file.size > 10 * 1024 * 1024) { setError('Chọn ảnh JPG, PNG hoặc WebP, tối đa 10 MB.'); return }
    setBusy(true); onBusyChange(true); setError('')
    try { const formData = new FormData(); formData.append('file', file); const result = await api(`/account/usages/${usageId}/images`, { method: 'POST', formData }); onChange({ reference: result.reference, url: result.url }) }
    catch (err) { setError(err.message) }
    finally { setBusy(false); onBusyChange(false) }
  }
  return <div className="full medical-upload"><span className="field-label">Ảnh minh chứng</span><input type="file" ref={input} hidden accept="image/jpeg,image/png,image/webp" onChange={upload} aria-label="Chọn ảnh minh chứng" /><div><button className="button secondary" type="button" disabled={disabled || busy} onClick={() => input.current.click()}><Icon name="plus" />{busy ? 'Đang tải ảnh…' : 'Tải ảnh minh chứng'}</button>{value.reference ? <button className="text-button danger-text" type="button" disabled={disabled || busy} onClick={() => onChange({ reference: '', url: '' })}>Gỡ ảnh</button> : null}</div><p className="form-help">JPG, PNG hoặc WebP, tối đa 10 MB. Ảnh chỉ cấp quyền xem tạm thời trong hồ sơ của bạn.</p>{value.url ? <img src={value.url} width="220" height="160" alt="Ảnh minh chứng đang chọn" /> : null}<Notice message={error} /></div>
}
