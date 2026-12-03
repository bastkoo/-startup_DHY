import ProductPhoto from './ProductPhoto'
import { money } from '../format'

export default function OrderItems({ items }) {
  return <div className="order-items">{items.map((item) => <article className="order-item" key={item.id || item.product_id}>
    <div className="order-item-image"><ProductPhoto key={item.image_url} src={item.image_url} name={item.name} /></div>
    <div className="order-item-copy"><h3>{item.name}</h3><p>Đơn giá {money(item.price)} <span>× {item.quantity} vòng</span></p></div>
    <strong>{money(item.line_total)}</strong>
  </article>)}</div>
}
