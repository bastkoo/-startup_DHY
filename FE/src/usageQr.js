export function usageLink(token, baseUrl = import.meta.env?.VITE_PUBLIC_APP_URL || `${window.location.origin}${window.location.pathname}`) {
  if (typeof token !== 'string' || !/^[A-Za-z0-9_-]{32,255}$/.test(token)) throw new Error('Token vòng không hợp lệ.')
  const link = new URL(baseUrl)
  if (!['http:', 'https:'].includes(link.protocol)) throw new Error('Địa chỉ ứng dụng không hợp lệ.')
  link.search = ''
  link.hash = `/v/${token}`
  return link.href
}

export async function generateUsageQr(token, baseUrl) {
  const link = usageLink(token, baseUrl)
  const { default: QRCode } = await import('qrcode')
  return { link, image: await QRCode.toDataURL(link, { width: 768, margin: 4, errorCorrectionLevel: 'M' }) }
}
