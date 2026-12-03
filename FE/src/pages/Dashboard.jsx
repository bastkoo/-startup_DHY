import useResource from '../hooks/useResource'
import Icon from '../components/Icon'
import { Empty, Loading, Notice, Status } from '../components/UI'
import { date, money, number } from '../format'

export default function Dashboard() {
  const { data, loading, error, reload } = useResource('/admin/dashboard')
  const maximum = data ? Math.max(...data.monthly.map((row) => row.sales + row.renewals), 1) : 1
  return <><div className="page-heading"><div><h1>Tổng quan</h1><p>Theo dõi hoạt động và những kết nối đang được chăm sóc.</p></div><a className="button" href="#/bracelets?new=1"><Icon name="plus" />Thêm vòng mới</a></div><Notice message={error} retry={reload} />{loading ? <Loading /> : data ? <>
    <section className="metrics" aria-label="Số liệu tổng quan">{[
      ['Doanh thu đã thanh toán', money(data.revenue), 'money', 'Tổng tiền mua vòng và gia hạn'],
      ['Mẫu vòng', number(data.bracelets), 'bracelet', 'Trong danh mục sản phẩm'],
      ['Tài khoản', number(data.users), 'users', `${number(data.locked_users)} tài khoản đang bị khóa`],
      ['Đơn mua vòng', number(data.orders), 'orders', `${number(data.renewals)} hóa đơn gia hạn`],
    ].map(([label, value, icon, detail]) => <div className="metric" key={label}><div className="metric-label">{label}<Icon name={icon} /></div><strong>{value}</strong><span>{detail}</span></div>)}</section>
    <div className="dashboard-middle"><section className="panel revenue-panel"><div className="panel-heading"><div><h2>Doanh thu 6 tháng gần đây</h2><p>Đơn vị: đồng · Chỉ tính hóa đơn đã thanh toán</p></div><span className="status">6 tháng</span></div><div className="chart-legend"><span><i className="sales-key" />Mua vòng</span><span><i className="renewal-key" />Gia hạn</span></div><div className="bar-chart" role="img" aria-label={`Doanh thu 6 tháng, tháng hiện tại ${money(data.month_revenue)}`}>
      {data.monthly.map((row) => <div className="chart-column" key={row.month}><span className="chart-value">{money(row.sales + row.renewals)}</span><div className="bar-track"><div className="bar-stack" style={{ height: `${(row.sales + row.renewals) / maximum * 100}%` }}><div className="bar-renewal" style={{ flex: row.renewals }} /><div className="bar-sales" style={{ flex: row.sales }} /></div></div><span className="chart-label">{new Intl.DateTimeFormat('vi-VN', { month: 'short', year: '2-digit' }).format(new Date(`${row.month}-01T00:00:00`))}</span></div>)}
    </div>{data.monthly.every((row) => !row.sales && !row.renewals) ? <p className="chart-empty">Chưa có doanh thu đã thanh toán trong 6 tháng gần đây.</p> : null}<p className="chart-note">Gia hạn được ghi nhận theo ngày bắt đầu kỳ hạn. Thời gian Việt Nam.</p></section>
    <section className="quick-panel"><h2>Công việc của bạn</h2><p>Quản lý danh mục và tài khoản ở một nơi.</p><a className="quick-link" href="#/bracelets?new=1"><Icon name="plus" /><div><strong>Thêm mẫu vòng</strong><span>Tên, hình ảnh và giá bán</span></div><Icon name="arrow" /></a><a className="quick-link" href="#/users?new=1"><Icon name="users" /><div><strong>Cấp tài khoản</strong><span>Thêm nhân viên vào hệ thống</span></div><Icon name="arrow" /></a><div className="month-summary"><span>Doanh thu tháng này</span><strong>{money(data.month_revenue)}</strong></div></section></div>
    <section className="panel"><div className="panel-heading"><div><h2>Tài khoản mới nhất</h2><p>Các tài khoản vừa được thêm vào hệ thống.</p></div><a className="text-button" href="#/users">Xem tất cả<Icon name="arrow" size={16} /></a></div>{data.recent_users.length ? <div className="table-scroll" tabIndex={0} aria-label="Bảng tài khoản mới nhất"><table><thead><tr><th>Họ tên</th><th>Số điện thoại</th><th>Vai trò</th><th>Ngày tạo</th><th>Trạng thái</th></tr></thead><tbody>{data.recent_users.map((user) => <tr key={user.id}><td><strong>{user.name}</strong></td><td>{user.phone}</td><td>{user.role === 1 ? 'Quản lý' : 'Nhân viên / người dùng'}</td><td>{date(user.created_at)}</td><td><Status locked={user.locked} /></td></tr>)}</tbody></table></div> : <Empty title="Chưa có tài khoản">Cấp tài khoản để bắt đầu quản lý người dùng.</Empty>}</section>
  </> : null}</>
}
