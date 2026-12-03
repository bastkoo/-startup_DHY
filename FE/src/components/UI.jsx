import { useEffect, useRef } from 'react'
import Icon from './Icon'

import { number } from '../format'

export function Notice({ message, retry }) {
  if (!message) return null
  return <div className="notice error" role="alert" tabIndex={-1}><Icon name="info" /><span>{message}</span>{retry ? <button className="text-button" onClick={retry}>Thử lại</button> : null}</div>
}

export function Empty({ title, children, action }) {
  return <div className="empty"><span className="empty-icon"><Icon name="bracelet" size={30} /></span><h3>{title}</h3><p>{children}</p>{action}</div>
}

export function Loading() {
  return <div className="loading" role="status" aria-label="Đang tải dữ liệu"><span /><span /><span /><p>Đang tải dữ liệu…</p></div>
}

export function Pagination({ data, onChange }) {
  return <div className="pagination"><span>{number(data.total)} kết quả · Trang {data.page}/{Math.max(1, data.pages)}</span><div><button className="button secondary small" disabled={data.page <= 1} onClick={() => onChange(data.page - 1)}>Trước</button><button className="button secondary small" disabled={data.page >= data.pages} onClick={() => onChange(data.page + 1)}>Sau</button></div></div>
}

export function Confirm({ title, children, onClose, onConfirm, busy, error, danger = true }) {
  const ref = useRef(null)
  useEffect(() => {
    const dialog = ref.current
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return <dialog ref={ref} className="confirm" aria-labelledby="confirm-title" onCancel={(event) => { if (busy) event.preventDefault(); else onClose() }}><h2 id="confirm-title">{title}</h2><p>{children}</p><Notice message={error} /><div className="form-actions"><button className="button secondary" disabled={busy} onClick={onClose}>Hủy</button><button className={`button ${danger ? 'danger' : ''}`} disabled={busy} onClick={onConfirm}>{busy ? 'Đang xử lý…' : 'Xác nhận'}</button></div></dialog>
}

export function Status({ locked }) {
  return <span className={`status ${locked ? 'locked' : ''}`}><Icon name={locked ? 'lock' : 'check'} size={14} />{locked ? 'Đã khóa' : 'Hoạt động'}</span>
}
