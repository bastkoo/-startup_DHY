import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { Notice } from './UI'
import Icon from './Icon'
import ImageUploader from './ImageUploader'

export default function Editor({ kind, item, currentUser, onClose, onSaved }) {
  const isUser = kind === 'users'
  const formRef = useRef(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [dirty, setDirty] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [images, setImages] = useState(item?.images?.map((image) => image.url) || [])
  useEffect(() => { formRef.current?.querySelector('input')?.focus() }, [])
  useEffect(() => {
    if (!dirty && !uploading) return
    const handler = (event) => { event.preventDefault(); event.returnValue = '' }
    window.addEventListener('beforeunload', handler)
    const guardLink = (event) => {
      const link = event.target.closest('a[href^="#/"]')
      if (link && !window.confirm('Bỏ các thay đổi chưa lưu?')) event.preventDefault()
    }
    document.addEventListener('click', guardLink, true)
    return () => { window.removeEventListener('beforeunload', handler); document.removeEventListener('click', guardLink, true) }
  }, [dirty, uploading])
  function close() { if (!busy && !uploading && (!dirty || window.confirm('Bỏ các thay đổi chưa lưu?'))) onClose() }
  async function submit(event) {
    event.preventDefault()
    const values = Object.fromEntries(new FormData(event.currentTarget))
    if (uploading) return
    const data = isUser ? { name: values.name, phone: values.phone, role: Number(values.role), locked: values.locked === 'true' } : { ...values, image_urls: images, price: Number(values.price), renewal_price: Number(values.renewal_price) }
    setBusy(true)
    setError('')
    try {
      await api(`/admin/${kind}${item?.id ? `/${item.id}` : ''}`, { method: item?.id ? 'PUT' : 'POST', data })
      onSaved(item?.id ? 'Đã lưu thay đổi.' : isUser ? 'Đã cấp tài khoản mới.' : 'Đã thêm vòng mới.')
    } catch (err) { setError(err.message); formRef.current?.querySelector('[role="alert"]')?.focus() }
    finally { setBusy(false) }
  }
  const self = item?.id === currentUser?.id
  return <section className="editor panel" aria-labelledby="editor-title"><div className="panel-heading"><div><h2 id="editor-title">{item?.id ? isUser ? 'Chỉnh sửa tài khoản' : 'Chỉnh sửa vòng' : isUser ? 'Cấp tài khoản mới' : 'Thêm vòng mới'}</h2><p>{isUser ? 'Tài khoản có thể đăng nhập bằng số điện thoại được cấp.' : 'Thông tin hiển thị trong danh mục vòng tay.'}</p></div><button className="icon-button" onClick={close} disabled={busy} aria-label="Đóng biểu mẫu"><Icon name="close" /></button></div><form ref={formRef} onSubmit={submit} onChange={() => setDirty(true)}><div className="form-grid"><label className="full">{isUser ? 'Họ và tên' : 'Tên vòng'}<input name="name" defaultValue={item?.name || ''} required maxLength={255} autoComplete={isUser ? 'name' : 'off'} /></label>
    {isUser ? <>
      <label>Số điện thoại<input name="phone" type="tel" inputMode="tel" autoComplete="tel" required maxLength={20} defaultValue={item?.phone || ''} /></label>
      <label>Vai trò<select name="role" defaultValue={item?.role ?? 0} disabled={self}><option value="0">Nhân viên / người dùng (0)</option><option value="1">Quản lý (1)</option></select>{self ? <input type="hidden" name="role" value="1" /> : null}</label>
      <label>Trạng thái<select name="locked" defaultValue={String(item?.locked ?? false)} disabled={self}><option value="false">Hoạt động</option><option value="true">Đã khóa</option></select>{self ? <input type="hidden" name="locked" value="false" /> : null}</label>
      <p className="form-help full">Vai trò 0 chưa có quyền truy cập trang quản lý. Chỉ quản lý (1) có thể quản trị hệ thống.</p>
    </> : <>
      <label>Giá bán (đ)<input name="price" type="number" inputMode="numeric" min="0" max="9007199254740991" step="1" required defaultValue={item?.price ?? ''} autoComplete="off" /></label>
      <label>Giá gia hạn / tháng (đ)<input name="renewal_price" type="number" inputMode="numeric" min="0" max="9007199254740991" step="1" required defaultValue={item?.renewal_price ?? ''} autoComplete="off" /></label>
      <label className="full">Mô tả<textarea name="description" rows="3" maxLength={10000} required defaultValue={item?.description || ''} /></label>
      <ImageUploader images={images} busy={busy || uploading} onBusyChange={setUploading} onChange={(next) => { setImages(next); setDirty(true) }} />
    </>}
    </div><Notice message={error} /><div className="form-actions"><button className="button secondary" type="button" disabled={busy || uploading} onClick={close}>Hủy</button><button className="button" disabled={busy || uploading}>{uploading ? 'Đang tải ảnh…' : busy ? 'Đang lưu…' : item?.id ? 'Lưu thay đổi' : isUser ? 'Cấp tài khoản' : 'Thêm vòng'}</button></div></form></section>
}
