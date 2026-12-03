import { useState } from 'react'
import AccountNav from '../components/AccountNav'
import { Confirm, Empty, Loading, Notice } from '../components/UI'
import Icon from '../components/Icon'
import useResource from '../hooks/useResource'
import useAction from '../hooks/useAction'

function AddressForm({ item, provinces, onClose, onSaved }) {
  const originalProvince = provinces.find((row) => row.name === item?.province)?.code || ''
  const [provinceCode, setProvinceCode] = useState(String(originalProvince))
  const [wardCode, setWardCode] = useState('')
  const { data: wards, error, loading, reload } = useResource(provinceCode ? `/locations/provinces/${provinceCode}/wards` : null)
  const selectedWard = wardCode || (String(originalProvince) === provinceCode ? String(wards?.find((row) => row.name === item?.ward)?.code || '') : '')
  const action = useAction()
  async function save(event) {
    event.preventDefault()
    const values = Object.fromEntries(new FormData(event.currentTarget))
    const result = await action.run(`/account/addresses${item?.id ? `/${item.id}` : ''}`, { method: item?.id ? 'PUT' : 'POST', data: { province_code: Number(provinceCode), ward_code: Number(selectedWard), detail: values.detail, is_default: values.is_default === 'on' } })
    if (result) onSaved()
  }
  return <section className="panel account-form-panel"><h2>{item?.id ? 'Sửa địa chỉ' : 'Thêm địa chỉ'}</h2><form onSubmit={save}><div className="form-grid"><label>Tỉnh / Thành phố<select name="province_code" required value={provinceCode} onChange={(event) => { setProvinceCode(event.target.value); setWardCode('') }}><option value="">Chọn tỉnh/thành phố</option>{provinces.map((row) => <option value={row.code} key={row.code}>{row.name}</option>)}</select></label><label>Phường / Xã<select name="ward_code" required disabled={!provinceCode || loading || Boolean(error)} value={selectedWard} onChange={(e) => setWardCode(e.target.value)}><option value="">{loading ? 'Đang tải phường/xã…' : 'Chọn phường/xã'}</option>{wards?.map((row) => <option value={row.code} key={row.code}>{row.name}</option>)}</select></label><label className="full">Địa chỉ cụ thể<input name="detail" autoComplete="street-address" maxLength={255} defaultValue={item?.detail || ''} required placeholder="Số nhà, tên đường…" /></label><label className="checkbox-label full"><input name="is_default" type="checkbox" defaultChecked={item?.is_default || false} />Đặt làm địa chỉ mặc định</label></div><Notice message={error} retry={reload} /><Notice message={action.error} /><div className="form-actions"><button type="button" className="button secondary" disabled={action.busy} onClick={onClose}>Hủy</button><button className="button" disabled={action.busy || loading || Boolean(error)}>{action.busy ? 'Đang lưu…' : 'Lưu địa chỉ'}</button></div></form></section>
}

export default function Addresses({ returnTo }) {
  const addresses = useResource('/account/addresses')
  const provinces = useResource('/locations/provinces')
  const [editing, setEditing] = useState(null)
  const [deleting, setDeleting] = useState(null)
  const [success, setSuccess] = useState('')
  const action = useAction()
  async function remove() {
    if (await action.run(`/account/addresses/${deleting.id}`, { method: 'DELETE' })) { setDeleting(null); addresses.reload(); setSuccess('Đã xóa địa chỉ.') }
  }
  return <div className="store-container customer-page"><div className="page-heading"><div><h1>Địa chỉ của tôi</h1><p>Chọn tỉnh/thành phố và phường/xã theo danh mục hiện tại.</p></div><button className="button" disabled={!provinces.data} onClick={() => setEditing({})}><Icon name="plus" />Thêm địa chỉ</button></div>{returnTo === 'checkout' ? <a className="text-button checkout-return-link" href="#/checkout">Quay lại đặt hàng<Icon name="arrow" size={18} /></a> : null}<AccountNav active="addresses" /><Notice message={provinces.error} retry={provinces.reload} /><Notice message={addresses.error} retry={addresses.reload} />{success ? <p className="notice success" role="status">{success}</p> : null}{editing && provinces.data ? <AddressForm key={editing.id || 'new'} item={editing} provinces={provinces.data} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); addresses.reload(); setSuccess('Đã lưu địa chỉ.') }} /> : null}{addresses.loading || provinces.loading ? <Loading /> : addresses.data?.length ? <div className="address-list">{addresses.data.map((address) => <article className="address-row panel" key={address.id}><Icon name="pin" size={24} /><div><h2>{address.detail}</h2><p>{address.ward}, {address.province}</p>{address.is_default ? <span className="status">Mặc định</span> : null}</div><div className="row-actions"><button className="text-button" disabled={!provinces.data} onClick={() => setEditing(address)}>Sửa</button><button className="icon-button danger-text" aria-label={`Xóa địa chỉ ${address.detail}`} onClick={() => setDeleting(address)}><Icon name="trash" size={18} /></button></div></article>)}</div> : !addresses.error ? <section className="panel"><Empty title="Bạn chưa thêm địa chỉ">Thêm địa chỉ để lưu thông tin nhận hàng trong tài khoản.</Empty></section> : null}{deleting ? <Confirm title="Xóa địa chỉ?" onClose={() => setDeleting(null)} onConfirm={remove} busy={action.busy} error={action.error}>{deleting.detail}, {deleting.ward}, {deleting.province} sẽ được xóa khỏi tài khoản.</Confirm> : null}<p className="location-source">Dữ liệu tỉnh/phường: <a href="https://provinces.open-api.vn/" target="_blank" rel="noreferrer">Province Open API, phiên bản sau sáp nhập 2025</a>.</p></div>
}
