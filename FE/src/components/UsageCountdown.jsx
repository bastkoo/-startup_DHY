import useClock from '../hooks/useClock'
import { usageTime } from '../usageTime'

export default function UsageCountdown({ endDate }) {
  const time = usageTime(endDate, useClock())
  return <p className={`usage-countdown ${['expired', 'expiring'].includes(time.state) ? 'danger-text' : ''}`}>
    <strong>{time.label}</strong>
    {time.state === 'expired' ? <span>Vui lòng liên hệ quản lý để được hỗ trợ gia hạn.</span> : null}
  </p>
}
