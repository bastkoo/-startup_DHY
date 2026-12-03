import { listHref } from '../transactionLinks'

export default function TransactionFilters({ route, query = '', renewal = false }) {
  const params = new URLSearchParams(query)
  const options = renewal ? [['pending', 'Chờ thanh toán'], ['paid', 'Đã thanh toán'], ['cancelled', 'Đã hủy']] : [['0', 'Chờ xác nhận'], ['1', 'Đang xử lý'], ['2', 'Đang giao'], ['3', 'Đã giao'], ['4', 'Đã hủy'], ['5', 'Không hoàn tất']]
  function submit(event) {
    event.preventDefault()
    const values = new FormData(event.currentTarget)
    const next = new URLSearchParams()
    for (const key of ['q', 'status', 'payment']) {
      const value = String(values.get(key) || '').trim()
      if (value) next.set(key, value)
    }
    window.location.hash = listHref(route, next.toString())
  }
  return <form className="transaction-filters" key={query} onSubmit={submit} role="search" aria-label={renewal ? 'Tìm kiếm và lọc yêu cầu gia hạn' : 'Tìm kiếm và lọc đơn hàng'}>
    <label className="transaction-search">Tìm kiếm<input name="q" type="search" maxLength={100} defaultValue={params.get('q') || ''} placeholder={renewal ? 'Mã yêu cầu, mã vòng, tên, SĐT…' : 'Mã đơn, tên người nhận, SĐT…'} /></label>
    <label>Trạng thái<select name="status" defaultValue={params.get('status') || ''} onChange={(event) => event.currentTarget.form.requestSubmit()}><option value="">Tất cả trạng thái</option>{options.map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label>
    {!renewal ? <label>Thanh toán<select name="payment" defaultValue={params.get('payment') || ''} onChange={(event) => event.currentTarget.form.requestSubmit()}><option value="">Tất cả thanh toán</option><option value="paid">Đã thanh toán</option><option value="unpaid">Chưa thanh toán</option></select></label> : null}
    <button className="button" type="submit">Tìm kiếm</button>
    {['q', 'status', 'payment'].some((key) => params.get(key)) ? <a className="text-button" href={`#/${route}`}>Xóa bộ lọc</a> : null}
  </form>
}
