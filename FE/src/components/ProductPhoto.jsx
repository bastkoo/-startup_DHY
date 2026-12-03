import { useState } from 'react'
import Icon from './Icon'

export default function ProductPhoto({ src, name, ...props }) {
  const [failed, setFailed] = useState(false)
  return src && !failed
    ? <img src={src} alt={name} width="420" height="350" loading="lazy" onError={() => setFailed(true)} {...props} />
    : <div className="no-product-photo"><Icon name="bracelet" size={54} /><span>Chưa có ảnh sản phẩm</span></div>
}
