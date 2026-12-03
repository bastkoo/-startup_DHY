import { useEffect, useState } from 'react'
import { api } from '../api'
import Icon from '../components/Icon'
import Editor from '../components/Editor'
import { Confirm, Empty, Loading, Notice, Pagination, Status } from '../components/UI'
import { date, money } from '../format'
import useResource from '../hooks/useResource'

function changeParams(updates) {
  const [route, query] = window.location.hash.split('?')
  const params = new URLSearchParams(query)
  for (const [key, value] of Object.entries(updates)) {
    if (value) params.set(key, String(value))
    else params.delete(key)
  }
  window.history.replaceState(null, '', `${route}${params.size ? `?${params}` : ''}`)
  window.dispatchEvent(new HashChangeEvent('hashchange'))
}

function ProductImage({ url }) {
  const [failed, setFailed] = useState(false)
  return url && !failed ? <img className="product-thumb" src={url} width="48" height="48" alt="" loading="lazy" onError={() => setFailed(true)} /> : <span className="product-thumb placeholder"><Icon name="bracelet" size={24} /></span>
}

export default function Collection({ kind, user, query }) {
  const isUser = kind === 'users'
  const params = new URLSearchParams(query)
  const search = params.get('q') || ''
  const role = params.get('role') || ''
  const locked = params.get('locked') || ''
  const page = params.get('page') || '1'
  const [debouncedSearch, setDebouncedSearch] = useState(search)
  const [editing, setEditing] = useState(null)
  const [confirm, setConfirm] = useState(null)
  const [actionError, setActionError] = useState('')
  const [busy, setBusy] = useState(false)
  const [success, setSuccess] = useState('')
  const [version, setVersion] = useState(0)
  useEffect(() => { const timer = setTimeout(() => setDebouncedSearch(search), 300); return () => clearTimeout(timer) }, [search])
  const filter = new URLSearchParams({ q: debouncedSearch, page, ...(isUser ? { role, locked } : {}) })
  const { data, loading, error, reload } = useResource(`/admin/${kind}?${filter}`, version)
  const creating = params.get('new') === '1'
  function closeEditor() { setEditing(null); changeParams({ new: '' }) }
  function saved(message) { closeEditor(); setSuccess(message); setVersion((value) => value + 1) }
  function ask(item, action) { setActionError(''); setConfirm({ item, action }) }
  async function perform() {
    setBusy(true)
    setActionError('')
    try {
      const locking = confirm.action === 'lock'
      await api(`/admin/${kind}/${confirm.item.id}${locking ? '/lock' : ''}`, { method: locking ? 'PATCH' : 'DELETE', ...(locking ? { data: { locked: !confirm.item.locked } } : {}) })
      setSuccess(locking ? confirm.item.locked ? 'Đã mở khóa tài khoản.' : 'Đã khóa tài khoản.' : isUser ? 'Đã xóa tài khoản.' : 'Đã xóa vòng.')
      setConfirm(null)
      if (data?.items.length === 1 && data.page > 1 && !locking) changeParams({ page: data.page - 1 })
      else setVersion((value) => value + 1)
    } catch (err) { setActionError(err.message) }
    finally { setBusy(false) }
  }
  return <><div className="page-heading"><div><h1>{isUser ? 'Quản lý tài khoản' : 'Quản lý vòng'}</h1><p>{isUser ? 'Cấp tài khoản, phân quyền và quản lý quyền truy cập.' : 'Danh mục vòng tay NFC & QR, giá bán và giá gia hạn.'}</p></div><button className="button" onClick={() => { setEditing(null); changeParams({ new: '1' }) }}><Icon name="plus" />{isUser ? 'Cấp tài khoản' : 'Thêm vòng mới'}</button></div>
    {success ? <div className="notice success" role="status"><Icon name="check" /><span>{success}</span><button className="icon-button" aria-label="Đóng thông báo" onClick={() => setSuccess('')}><Icon name="close" size={16} /></button></div> : null}
    {editing || creating ? <Editor key={editing?.id || 'new'} kind={kind} item={editing} currentUser={user} onClose={closeEditor} onSaved={saved} /> : null}
    <section className="panel collection-panel"><div className="collection-toolbar"><div className="search-field"><Icon name="search" /><input name="search" aria-label={isUser ? 'Tìm tên hoặc số điện thoại' : 'Tìm tên vòng'} type="search" placeholder={isUser ? 'Tìm tên hoặc số điện thoại…' : 'Tìm tên vòng…'} autoComplete="off" value={search} onChange={(event) => changeParams({ q: event.target.value, page: '' })} /></div>{isUser ? <div className="filters"><select aria-label="Lọc vai trò" value={role} onChange={(event) => changeParams({ role: event.target.value, page: '' })}><option value="">Tất cả vai trò</option><option value="1">Quản lý</option><option value="0">Nhân viên / người dùng</option></select><select aria-label="Lọc trạng thái tài khoản" value={locked} onChange={(event) => changeParams({ locked: event.target.value, page: '' })}><option value="">Tất cả trạng thái</option><option value="false">Hoạt động</option><option value="true">Đã khóa</option></select></div> : <span className="muted">{data ? `${data.total} mẫu vòng` : 'Danh mục sản phẩm'}</span>}</div><Notice message={error} retry={reload} />{loading ? <Loading /> : data?.items.length ? <><div className="table-scroll" tabIndex={0} aria-label={isUser ? 'Danh sách tài khoản' : 'Danh sách vòng'}><table><thead><tr>{isUser ? <><th>Họ tên</th><th>Số điện thoại</th><th>Vai trò</th><th>Trạng thái</th><th>Ngày tạo</th></> : <><th>Sản phẩm</th><th className="numeric">Giá bán</th><th className="numeric">Gia hạn / tháng</th></>}<th className="actions-header">Thao tác</th></tr></thead><tbody>{data.items.map((item) => <tr key={item.id}>{isUser ? <><td><div className="person-cell"><span className="avatar small-avatar">{item.name.slice(0, 1)}</span><div><strong>{item.name}</strong><small>#{item.id}{item.id === user.id ? ' · Bạn' : ''}</small></div></div></td><td>{item.phone}</td><td>{item.role === 1 ? <span className="role-label">Quản lý</span> : 'Nhân viên / người dùng'}</td><td><Status locked={item.locked} /></td><td>{date(item.created_at)}</td></> : <><td><div className="product-cell"><ProductImage key={item.image_url} url={item.image_url} /><div><strong>{item.name}</strong><span className="product-description">{item.description}</span><small>#{item.id} · {item.images?.length || 0} ảnh</small></div></div></td><td className="numeric"><strong>{money(item.price)}</strong></td><td className="numeric">{money(item.renewal_price)}</td></>}<td><div className="row-actions">{isUser ? <a className="icon-button" href={`#/assigned-bracelets?user_id=${item.id}`} aria-label={`Xem vòng của ${item.name}`} title="Vòng của tài khoản"><Icon name="bracelet" size={18} /></a> : null}<button className="icon-button" aria-label={`Sửa ${item.name}`} title="Chỉnh sửa" onClick={() => { changeParams({ new: '' }); setEditing(item); setSuccess(''); window.scrollTo({ top: 0, behavior: 'instant' }) }}><Icon name="edit" size={18} /></button>{isUser ? <button className="icon-button" disabled={item.id === user.id} aria-label={`${item.locked ? 'Mở khóa' : 'Khóa'} ${item.name}`} title={item.locked ? 'Mở khóa' : 'Khóa tài khoản'} onClick={() => ask(item, 'lock')}><Icon name={item.locked ? 'unlock' : 'lock'} size={18} /></button> : null}<button className="icon-button danger-text" disabled={isUser && item.id === user.id} aria-label={`Xóa ${item.name}`} title="Xóa" onClick={() => ask(item, 'delete')}><Icon name="trash" size={18} /></button></div></td></tr>)}</tbody></table></div><Pagination data={data} onChange={(next) => changeParams({ page: next })} /></> : !error ? <Empty title={search || role || locked ? 'Không tìm thấy kết quả' : isUser ? 'Chưa có tài khoản' : 'Danh mục vòng đang trống'} action={<button className="button secondary" onClick={() => search || role || locked ? changeParams({ q: '', role: '', locked: '', page: '' }) : changeParams({ new: '1' })}>{search || role || locked ? 'Xóa bộ lọc' : isUser ? 'Cấp tài khoản đầu tiên' : 'Thêm mẫu vòng đầu tiên'}</button>}>{search || role || locked ? 'Thử từ khóa khác hoặc bỏ bớt bộ lọc.' : isUser ? 'Thêm tài khoản để bắt đầu phân quyền truy cập.' : 'Thêm tên, mô tả và giá bán cho mẫu vòng của bạn.'}</Empty> : null}</section>
    {confirm ? <Confirm title={confirm.action === 'lock' ? confirm.item.locked ? 'Mở khóa tài khoản?' : 'Khóa tài khoản?' : isUser ? 'Xóa tài khoản?' : 'Xóa mẫu vòng?'} onClose={() => setConfirm(null)} onConfirm={perform} busy={busy} error={actionError} danger={confirm.action === 'delete' || !confirm.item.locked}><strong>{confirm.item.name}</strong>{confirm.action === 'lock' ? confirm.item.locked ? ' sẽ có thể đăng nhập trở lại.' : ' sẽ không thể đăng nhập hoặc tiếp tục sử dụng phiên hiện tại.' : ' sẽ bị xóa vĩnh viễn. Thao tác này không thể hoàn tác.'}</Confirm> : null}
  </>
}
