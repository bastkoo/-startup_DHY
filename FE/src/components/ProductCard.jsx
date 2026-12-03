import Icon from './Icon'
import ProductPhoto from './ProductPhoto'
import { money } from '../format'

export default function ProductCard({ product, busy, onAdd }) {
  const link = `#/product/${product.id}`

  return (
    <article className="product-card product-card-compact" data-reveal="lift">
      <a className="product-card-media" href={link} aria-label={`Xem ${product.name}`}>
        <ProductPhoto key={product.image_url} src={product.image_url} name={product.name} />
      </a>

      <div className="product-card-body">
        <a className="product-card-title" href={link} title={product.name}>
          <h3>{product.name}</h3>
        </a>
        <div className="product-card-purchase">
          <strong>{money(product.price)}</strong>
          <button className="product-quick-add" disabled={busy !== null} onClick={() => onAdd(product)} aria-label={`Thêm ${product.name} vào giỏ hàng`} aria-busy={busy === product.id} title="Thêm vào giỏ hàng">
            <Icon name={busy === product.id ? 'renewal' : 'cart'} size={20} />
          </button>
        </div>
      </div>
    </article>
  )
}
