import Icon from './Icon'
import { dateTime } from '../format'

export default function OrderTimeline({ tracking, status }) {
  return <section className={`order-tracking ${tracking.stopped ? 'is-stopped' : ''}`} aria-labelledby="tracking-title"><h2 id="tracking-title">Theo dõi đơn hàng</h2><div className="order-tracking-scroll" role="region" tabIndex={0} aria-label="Tiến trình xử lý đơn hàng"><ol className="order-timeline" style={{ '--order-progress': tracking.current_index / 3 }}>
    {tracking.steps.map((step) => <li className={`order-step ${step.state}`} key={step.label} aria-current={step.state === 'current' ? 'step' : undefined}><span className="order-step-dot">{step.state === 'complete' ? <Icon name="check" size={18} /> : step.state === 'current' ? <span /> : null}</span><strong>{step.label}</strong><small>{step.at ? dateTime(step.at) : step.state === 'current' ? 'Đang thực hiện' : 'Chưa thực hiện'}</small></li>)}
  </ol></div><p className="order-tracking-caption">{status === 4 ? 'Đơn hàng đã được hủy.' : status === 3 ? 'Đơn hàng đã được giao thành công.' : status === 5 ? 'Đơn hàng không hoàn tất. Vui lòng liên hệ quản lý để kiểm tra.' : status === 2 ? 'Đơn hàng đang được giao đến địa chỉ nhận hàng của bạn.' : status === 1 ? 'Đơn hàng của bạn đang được chuẩn bị.' : 'Đã nhận đơn hàng, đang chờ xác nhận.'}</p></section>
}
