import { money } from '../format'
import Icon from './Icon'

export default function TransactionCard({ href, code, name, meta, quantity, statusLabel, statusValue, paymentText, total, note, environment }) {
  return <a className="transaction-card" href={href}>
    <div className="transaction-card-person"><strong className="transaction-card-code">{code}</strong><h2>{name}</h2><p>{meta}</p></div>
    <div className="transaction-card-state"><span className={`order-status order-status-${statusValue}`}>{statusLabel}</span>{paymentText ? <span>{paymentText}</span> : null}{environment === 'sandbox' ? <span className="sepay-sandbox">Sandbox · Thử nghiệm</span> : null}</div>
    <div className="transaction-card-total"><strong>{money(total)}</strong><span>{quantity}</span>{note ? <small>{note}</small> : null}</div>
    <Icon name="arrow" size={20} />
  </a>
}
