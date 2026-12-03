import { useState } from 'react'
import { api } from '../api'
import useResource from '../hooks/useResource'
import Icon from './Icon'
import { Confirm, Loading, Notice } from './UI'
import { usageLink } from '../usageQr'

export default function UsageSharing({ usageId, adminLocked = false }) {
  const sharing = useResource(`/account/usages/${usageId}/sharing`, adminLocked)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [rotating, setRotating] = useState(false)
  const link = sharing.data ? usageLink(sharing.data.public_token) : ''
  async function save(event) {
    event.preventDefault()
    const consent = new FormData(event.currentTarget).get('consent') === 'on'
    await mutate('', 'PUT', { enabled: !sharing.data.enabled, consent })
  }
  async function mutate(suffix, method, data) {
    setBusy(true); setError(''); setMessage('')
    try {
      await api(`/account/usages/${usageId}/sharing${suffix}`, { method, data })
      setRotating(false); sharing.reload(); setMessage('Đã cập nhật liên kết chia sẻ.')
    } catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }
  async function copy() {
    try { await navigator.clipboard.writeText(link); setMessage('Đã sao chép liên kết.') }
    catch { setError('Không sao chép tự động được. Hãy chọn và sao chép liên kết bên dưới.') }
  }
  return <section className="usage-sharing" aria-labelledby="sharing-title">
    <div className="usage-section-heading"><Icon name="qr" /><div><h2 id="sharing-title">Trang thông tin khi quét vòng</h2><p>Liên kết riêng để lưu vào QR hoặc NFC, mở được trên điện thoại.</p></div></div>
    <Notice message={sharing.error} retry={sharing.reload} />
    {sharing.loading ? <Loading /> : sharing.data ? <>
      <p className="sharing-state"><Icon name={sharing.data.admin_locked || !sharing.data.enabled ? 'lock' : 'unlock'} size={18} />{sharing.data.admin_locked ? 'Quản lý đã khóa vòng, liên kết đang bị chặn' : sharing.data.enabled ? 'Đã bật chia sẻ, liên kết được phép truy cập' : 'Đã tắt chia sẻ, liên kết không thể truy cập'}</p>
      <p>Trang này hiển thị tên người đeo, liên hệ khẩn cấp, nhóm máu, bệnh/dị ứng được đánh dấu ưu tiên và tên thuốc đang dùng. Ảnh minh chứng, mô tả chi tiết và địa chỉ tài khoản được giữ riêng tư. Vòng cần còn hạn và đang hoạt động để mở trang.</p>
      <form onSubmit={save}>
        {!sharing.data.enabled && !sharing.data.admin_locked ? <label className="checkbox-label"><input type="checkbox" name="consent" required />Tôi là người đeo hoặc người giám hộ được phép và đồng ý chia sẻ các thông tin trên với người có liên kết.</label> : null}
        <div className="sharing-actions"><button className="button secondary" disabled={busy || sharing.loading || (sharing.data.admin_locked && !sharing.data.enabled)}>{busy ? 'Đang lưu…' : sharing.data.enabled ? 'Tắt chia sẻ' : 'Bật chia sẻ'}</button>
          {sharing.data.enabled && !sharing.data.admin_locked ? <a className="button" href={link} target="_blank" rel="noreferrer">Xem trang trên điện thoại<Icon name="arrow" size={18} /></a> : null}</div>
      </form>
      <label className="share-link-label">Liên kết của vòng<input readOnly value={link} onFocus={(event) => event.target.select()} /></label>
      <div className="sharing-actions"><button className="text-button" onClick={copy}><Icon name="copy" size={16} />Sao chép liên kết</button><button className="text-button danger-text" disabled={busy || sharing.data.admin_locked} onClick={() => { setError(''); setRotating(true) }}>Tạo lại liên kết</button></div>
      {rotating ? <Confirm title="Thay liên kết của vòng?" busy={busy} error={error} onClose={() => setRotating(false)} onConfirm={() => mutate('/rotate', 'POST')}>Liên kết cũ sẽ ngừng hoạt động. Bạn cần ghi lại liên kết mới lên QR/NFC đã sử dụng.</Confirm> : null}
    </> : null}
    {!rotating ? <Notice message={error} /> : null}{message ? <p role="status" className="success-text">{message}</p> : null}
  </section>
}
