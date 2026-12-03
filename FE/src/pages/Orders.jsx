import useResource from '../hooks/useResource'
import { Empty, Loading, Notice, Pagination } from '../components/UI'
import TransactionFilters from '../components/TransactionFilters'
import { detailHref, listHref } from '../transactionLinks'
import TransactionCard from '../components/TransactionCard'
import { dateTime } from '../format'

export default function Orders({ admin = false, query = '' }) {
  const params = new URLSearchParams(query)
  const resource = useResource(`/${admin ? 'admin' : 'account'}/orders?${params}`)
  const route = admin ? 'orders' : 'my-orders'
  const filtered = ['q', 'status', 'payment'].some((key) => params.get(key))
  const content = <>
    <div className="page-heading"><div><h1>{admin ? 'Xử lý đơn hàng' : 'Đơn hàng của tôi'}</h1><p>{admin ? 'Chọn đơn để cập nhật ngay trạng thái và tiến trình giao hàng.' : 'Chọn đơn để xem chi tiết và theo dõi giao hàng.'}</p></div>{!admin ? <a className="text-button" href="#/home?section=products">Tiếp tục xem vòng</a> : <button className="button secondary" onClick={resource.reload}>Làm mới</button>}</div>
    <TransactionFilters route={route} query={query} />
    <Notice message={resource.error} retry={resource.reload} />
    {resource.loading ? <Loading /> : resource.data?.items.length ? <>
      <p className="transaction-result" role="status">{resource.data.total} đơn hàng{filtered ? ' phù hợp' : ''}</p>
      <div className="transaction-list">{resource.data.items.map((order) => <TransactionCard key={order.id}
        href={detailHref(admin ? 'manage-order' : 'order', order.id, query)} code={`Đơn #${order.id}`}
        name={order.recipient_name || 'Đơn cũ chưa lưu người nhận'} meta={[dateTime(order.created_at), order.recipient_phone].filter(Boolean).join(' · ')}
        quantity={`${order.item_count} vòng`} statusLabel={order.status_label} statusValue={order.status} environment={order.sepay?.payment?.environment || order.sepay?.environment}
        paymentText={order.paid ? 'Đã thanh toán' : 'Chưa thanh toán'} total={order.total} note={order.shipping_fee === null ? 'Chưa gồm phí giao hàng' : ''} />)}</div>
      <Pagination data={resource.data} onChange={(page) => { window.location.hash = listHref(route, query, page) }} />
    </> : !resource.error ? <section className="panel"><Empty title={filtered ? 'Không tìm thấy đơn phù hợp' : 'Chưa có đơn hàng'} action={filtered ? <a className="button secondary" href={`#/${route}`}>Xóa bộ lọc</a> : null}>{filtered ? 'Thử từ khóa khác hoặc thay đổi bộ lọc trạng thái.' : admin ? 'Đơn mới sẽ hiển thị khi khách xác nhận đặt hàng.' : 'Chọn vòng, thêm vào giỏ và xác nhận đặt hàng để bắt đầu.'}</Empty></section> : null}
  </>
  return admin ? content : <div className="store-container customer-page">{content}</div>
}
