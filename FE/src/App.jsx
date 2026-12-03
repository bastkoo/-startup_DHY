import { useCallback, useEffect, useState } from 'react'
import { api, getToken, setToken } from './api'
import Layout from './components/Layout'
import { navigation } from './navigation'
import { Empty, Loading, Notice } from './components/UI'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Collection from './pages/Collection'
import Promotions from './pages/Promotions'
import StoreLayout from './components/StoreLayout'
import StoreHome from './pages/StoreHome'
import ProductDetail from './pages/ProductDetail'
import Cart from './pages/Cart'
import CustomerAccount from './pages/CustomerAccount'
import Addresses from './pages/Addresses'
import MedicalProfiles from './pages/MedicalProfiles'
import CartSyncNotice from './components/CartSyncNotice'
import { syncGuestCart } from './cartService'
import { GUEST_CART_EVENT, readGuestCart } from './guestCart'
import './App.css'
import './styles/store.css'
import './styles/product.css'

export default function App() {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(Boolean(getToken()))
  const [sessionError, setSessionError] = useState('')
  const [sessionVersion, setSessionVersion] = useState(0)
  const [hash, setHash] = useState(window.location.hash)
  const [cartVersion, setCartVersion] = useState(0)
  const [cartSyncError, setCartSyncError] = useState('')
  const [cartSyncMessage, setCartSyncMessage] = useState('')
  const [cartSyncBusy, setCartSyncBusy] = useState(false)
  const synchronizeCart = useCallback(async (currentUser) => {
    setCartSyncError(''); setCartSyncBusy(true)
    try {
      const result = await syncGuestCart(currentUser)
      if (result) {
        setCartVersion((value) => value + 1)
        setCartSyncMessage(result.skipped_product_ids.length ? `Đã lưu giỏ hàng vào tài khoản. ${result.skipped_product_ids.length} mẫu vòng không còn trong danh mục đã được bỏ qua.` : 'Đã lưu giỏ hàng phiên vào tài khoản.')
      }
    } catch (error) { setCartSyncError(error.message) }
    finally { setCartSyncBusy(false) }
  }, [])
  useEffect(() => {
    const handler = () => setHash(window.location.hash)
    window.addEventListener('hashchange', handler)
    return () => window.removeEventListener('hashchange', handler)
  }, [])
  useEffect(() => {
    const expired = () => { setUser(null); setToken(null); setChecking(false) }
    window.addEventListener('session-expired', expired)
    return () => window.removeEventListener('session-expired', expired)
  }, [])
  useEffect(() => {
    if (!user) return
    const transferred = () => {
      try {
        if (!readGuestCart().items.length) { setCartSyncError(''); setCartVersion((value) => value + 1) }
      } catch (error) { setCartSyncError(error.message) }
    }
    window.addEventListener(GUEST_CART_EVENT, transferred)
    return () => window.removeEventListener(GUEST_CART_EVENT, transferred)
  }, [user])
  useEffect(() => {
    if (!getToken()) return
    const controller = new AbortController()
    api('/auth/me', { signal: controller.signal }).then(async (result) => {
      if (controller.signal.aborted) return
      await synchronizeCart(result)
      if (!controller.signal.aborted && getToken()) setUser(result)
    }).catch((error) => {
      if (!controller.signal.aborted && getToken()) setSessionError(error.message)
    }).finally(() => { if (!controller.signal.aborted) setChecking(false) })
    return () => controller.abort()
  }, [sessionVersion, synchronizeCart])
  function logout() { setToken(null); setUser(null); setSessionError(''); setCartSyncError(''); setCartSyncMessage(''); window.location.hash = '/home' }
  async function loggedIn(result) {
    setChecking(true)
    await synchronizeCart(result)
    if (getToken()) setUser(result)
    setChecking(false)
    const next = new URLSearchParams(hash.split('?')[1]).get('next')
    const validNext = next && /^(cart|account|addresses|my-bracelets|product\/\d+)$/.test(next)
    window.location.hash = `/${validNext ? next : 'home'}`
  }
  const [path = '', query = ''] = hash.replace(/^#\/?/, '').split('?')
  const isAdmin = navigation.some((item) => item.id === path)
  const privatePage = ['account', 'addresses', 'my-bracelets'].includes(path) || isAdmin
  const onCartChange = () => setCartVersion((value) => value + 1)
  const cartSyncNotice = user ? <CartSyncNotice error={cartSyncError} message={cartSyncMessage} busy={cartSyncBusy} onRetry={() => synchronizeCart(user)} onDismiss={() => setCartSyncMessage('')} /> : null
  if (checking) return <main className="session-screen"><Loading /></main>
  if (sessionError) return <main className="session-screen"><Notice message={sessionError} retry={() => { setChecking(true); setSessionError(''); setSessionVersion((value) => value + 1) }} /><button className="button secondary" onClick={logout}>Quay lại đăng nhập</button></main>
  if ((!user && privatePage) || (path === 'login' && !user)) return <Login onLogin={loggedIn} />
  if (isAdmin && user?.role === 1) return <Layout user={user} page={path} onLogout={logout}>{cartSyncNotice}{path === 'dashboard' ? <Dashboard /> : path === 'promotions' ? <Promotions query={query} /> : path === 'bracelets' || path === 'users' ? <Collection key={path} kind={path} user={user} query={query} /> : <><div className="page-heading"><div><h1>{path === 'orders' ? 'Xử lý đơn hàng' : 'Gia hạn vòng'}</h1><p>Chức năng ở giai đoạn tiếp theo.</p></div></div><section className="panel"><Empty title="Chưa triển khai trong phiên bản này" action={<a href="#/dashboard" className="button secondary">Về tổng quan</a>}>Hiện bạn có thể quản lý danh mục vòng, chương trình giảm giá và tài khoản.</Empty></section></>}</Layout>
  const productId = /^product\/(\d+)$/.exec(path)?.[1]
  return <StoreLayout user={user} onLogout={logout} cartVersion={cartVersion}>{cartSyncNotice}{isAdmin ? <div className="store-container customer-page"><Empty title="Bạn không có quyền quản trị" action={<a href="#/home" className="button secondary">Về trang chủ</a>}>Chức năng này chỉ dành cho quản lý.</Empty></div> : path === 'cart' ? <Cart user={user} onCartChange={onCartChange} cartVersion={cartVersion} /> : path === 'account' ? <CustomerAccount user={user} onUserChange={setUser} /> : path === 'addresses' ? <Addresses /> : path === 'my-bracelets' ? <MedicalProfiles /> : productId ? <ProductDetail key={productId} id={productId} user={user} onCartChange={onCartChange} /> : <StoreHome user={user} onCartChange={onCartChange} query={query} />}</StoreLayout>
}
