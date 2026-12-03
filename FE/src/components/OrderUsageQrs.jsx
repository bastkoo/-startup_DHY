import { useEffect, useState } from 'react'
import Icon from './Icon'
import { Empty, Loading, Notice } from './UI'
import { generateUsageQr, usageLink } from '../usageQr'

function UsageQr({ usage }) {
  const link = usageLink(usage.public_token)
  const [result, setResult] = useState({ link: '', image: '', error: '' })
  const [retry, setRetry] = useState(0)
  useEffect(() => {
    let cancelled = false
    generateUsageQr(usage.public_token)
      .then(({ image }) => { if (!cancelled) setResult({ link, image, error: '' }) })
      .catch(() => { if (!cancelled) setResult({ link, image: '', error: 'Chưa tạo được ảnh QR. Vui lòng thử lại.' }) })
    return () => { cancelled = true }
  }, [link, retry, usage.public_token])
  return <article className="usage-qr"><div className="usage-qr-image">{result.link !== link ? <Loading /> : result.error ? <Notice message={result.error} retry={() => { setResult({ link: '', image: '', error: '' }); setRetry((value) => value + 1) }} /> : <img src={result.image} alt={`Mã QR truy cập vòng #${usage.id}`} width="220" height="220" />}</div>
    <h3>Vòng #{usage.id}</h3><p>{usage.product_name}</p><p>{usage.wearer_name}</p>
    <div className="usage-qr-actions">{result.link === link && result.image ? <a className="button" href={result.image} download={`vong-${usage.id}.png`}><Icon name="download" size={18} />Tải QR</a> : null}<a className="text-button" href={link} target="_blank" rel="noreferrer">Mở liên kết vòng</a></div>
  </article>
}

export default function OrderUsageQrs({ usages = [] }) {
  return <section className="order-qr-section"><div className="order-products-heading"><h2><Icon name="qr" size={22} />Mã QR của vòng</h2><span>{usages.length} vòng đã liên kết</span></div><p className="order-qr-note">Mỗi chiếc vòng có QR riêng dẫn tới liên kết token. QR được tạo ngay trong ứng dụng; liên kết chỉ hiển thị thông tin khi vòng còn hạn, chủ vòng cho phép chia sẻ và vòng không bị quản lý khóa.</p>
    {usages.length ? <div className="usage-qr-grid">{usages.map((usage) => <UsageQr key={usage.id} usage={usage} />)}</div> : <div className="panel"><Empty title="Đơn cũ chưa có vòng liên kết">Không tự ghép vòng khi dữ liệu chưa đủ để xác định chính xác.</Empty></div>}
  </section>
}
