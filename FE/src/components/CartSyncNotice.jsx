import { Notice } from './UI'
import Icon from './Icon'

export default function CartSyncNotice({ error, message, busy, onRetry, onDismiss }) {
  if (!error && !message) return null
  return <div className="cart-sync-notice">
    {error ? <Notice message={`Chưa lưu được giỏ hàng phiên: ${error} Giỏ phiên vẫn được giữ để thử lại.`} retry={busy ? undefined : onRetry} /> : <div className="notice success" role="status"><Icon name="check" /><span>{message}</span><button className="icon-button" aria-label="Đóng thông báo lưu giỏ hàng" onClick={onDismiss}><Icon name="close" size={16} /></button></div>}
    {busy ? <p className="form-help" role="status">Đang lưu giỏ hàng phiên…</p> : null}
  </div>
}
