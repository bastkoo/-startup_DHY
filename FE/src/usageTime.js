export function usageTime(endDate, now = Date.now()) {
  const end = endDate ? Date.parse(endDate) : NaN
  if (!Number.isFinite(end)) return { state: 'unknown', label: 'Chưa có thời hạn sử dụng' }
  const remaining = end - now
  if (remaining <= 0) return { state: 'expired', days: 0, label: 'Đã hết hạn sử dụng' }
  const seconds = Math.ceil(remaining / 1000)
  const days = Math.floor(seconds / 86400)
  const hours = Math.floor(seconds % 86400 / 3600)
  const minutes = Math.floor(seconds % 3600 / 60)
  return { state: remaining <= 15 * 86400000 ? 'expiring' : 'active', days: Math.ceil(remaining / 86400000),
    label: `Còn ${days} ngày ${hours} giờ ${minutes} phút ${seconds % 60} giây` }
}

export function usageAlertKey(usage, state) {
  return `${usage.id}:${usage.end_date}:${state}`
}
