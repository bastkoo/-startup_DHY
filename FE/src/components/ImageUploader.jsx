import { useRef, useState } from 'react'
import { api } from '../api'
import Icon from './Icon'
import { Notice } from './UI'

export default function ImageUploader({ images, onChange, busy, onBusyChange }) {
  const inputRef = useRef(null)
  const [error, setError] = useState('')
  const [progress, setProgress] = useState('')
  async function upload(event) {
    const files = Array.from(event.target.files)
    event.target.value = ''
    if (!files.length) return
    setError('')
    if (images.length + files.length > 8) { setError('Mỗi vòng có tối đa 8 ảnh. Hãy chọn ít ảnh hơn.'); return }
    if (files.some((file) => !['image/jpeg', 'image/png', 'image/webp'].includes(file.type) || file.size > 10 * 1024 * 1024)) {
      setError('Chọn ảnh JPG, PNG hoặc WebP, tối đa 10 MB mỗi ảnh.'); return
    }
    onBusyChange(true)
    const uploaded = [...images]
    try {
      for (let index = 0; index < files.length; index++) {
        setProgress(`Đang tải ảnh ${index + 1}/${files.length}…`)
        const formData = new FormData()
        formData.append('file', files[index])
        const result = await api('/admin/images', { method: 'POST', formData })
        uploaded.push(result.url)
        onChange([...uploaded])
      }
    } catch (err) { setError(`${err.message} Các ảnh tải thành công vẫn được giữ; bạn có thể chọn lại ảnh còn thiếu.`) }
    finally { onBusyChange(false); setProgress('') }
  }
  return <div className="full"><span className="field-label" id="images-label">Hình ảnh vòng</span><div className="image-uploader" role="group" aria-labelledby="images-label"><input ref={inputRef} type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={upload} hidden aria-label="Chọn hình ảnh vòng" /><button type="button" className="button secondary" disabled={busy || images.length >= 8} onClick={() => inputRef.current.click()}><Icon name="plus" />{progress || 'Tải ảnh lên Cloudinary'}</button><p>Tối đa 8 ảnh · JPG, PNG, WebP · 10 MB/ảnh. Ảnh đầu tiên là ảnh đại diện.</p><span role="status" className="form-help">{progress}</span>{error ? <Notice message={error} /> : null}<div className="image-gallery">{images.map((url, index) => <div className="gallery-item" key={url}><img src={url} width="132" height="104" alt={`Ảnh vòng ${index + 1}`} /><div>{index === 0 ? <span className="status">Ảnh đại diện</span> : <button type="button" className="text-button" disabled={busy} onClick={() => onChange([url, ...images.filter((_, current) => current !== index)])}>Đặt đại diện</button>}<button type="button" className="icon-button danger-text" disabled={busy} aria-label={`Gỡ ảnh ${index + 1}`} onClick={() => onChange(images.filter((_, current) => current !== index))}><Icon name="close" size={16} /></button></div></div>)}</div></div></div>
}
