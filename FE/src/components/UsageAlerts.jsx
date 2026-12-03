import { useEffect, useState } from 'react'
import useResource from '../hooks/useResource'
import useClock from '../hooks/useClock'
import { usageAlertKey, usageTime } from '../usageTime'
import Icon from './Icon'

export default function UsageAlerts({ userId }) {
  const usages = useResource('/account/usages', 0, { keepPreviousData: true })
  const now = useClock(60000)
  const storageKey = `usage-alerts:${userId}`
  const [dismissed, setDismissed] = useState(() => {
    try {
      const saved = JSON.parse(sessionStorage.getItem(storageKey) || '[]')
      return Array.isArray(saved) ? saved.filter((key) => typeof key === 'string') : []
    } catch { return [] }
  })
  const { reload } = usages
  useEffect(() => {
    const refresh = () => { if (document.visibilityState === 'visible') reload() }
    const timer = window.setInterval(refresh, 60000)
    window.addEventListener('focus', refresh)
    document.addEventListener('visibilitychange', refresh)
    return () => {
      window.clearInterval(timer); window.removeEventListener('focus', refresh)
      document.removeEventListener('visibilitychange', refresh)
    }
  }, [reload])

  function dismiss(key) {
    const next = [...dismissed, key]
    setDismissed(next)
    try { sessionStorage.setItem(storageKey, JSON.stringify(next)) } catch { /* Closing still works for this visit. */ }
  }
  const alerts = (usages.data || []).map((usage) => ({ usage, time: usageTime(usage.end_date, now) }))
    .filter(({ usage, time }) => ['expired', 'expiring'].includes(time.state) && !dismissed.includes(usageAlertKey(usage, time.state)))
  if (usages.error) return <div className="usage-alerts"><p className="usage-alert-error" role="status">Chưa kiểm tra được thời hạn vòng. <button className="text-button" onClick={reload}>Thử lại</button></p></div>
  if (!alerts.length) return null
  return <section className="usage-alerts" aria-label="Cảnh báo thời hạn vòng"><div role="status" aria-live="polite">
    {alerts.map(({ usage, time }) => {
      const key = usageAlertKey(usage, time.state)
      return <div className="usage-alert" key={key}>
        <Icon name="info" size={22} />
        <div><strong>Vòng {usage.product_name} #{usage.id} {time.state === 'expired' ? 'đã hết hạn sử dụng.' : `còn hạn trong ${time.days} ngày.`}</strong>
          <p>{usage.wearer_name} · {time.state === 'expired' ? 'Vào quản lý vòng để xem thông tin và liên hệ hỗ trợ gia hạn.' : 'Kiểm tra thời hạn và chuẩn bị gia hạn để tiếp tục sử dụng.'}</p>
          <a href={`#/my-bracelets?usage=${usage.id}`}>Quản lý vòng này</a>
        </div>
        <button className="icon-button" aria-label={`Đóng cảnh báo vòng ${usage.product_name} #${usage.id}`} onClick={() => dismiss(key)}><Icon name="close" size={18} /></button>
      </div>
    })}
  </div></section>
}
