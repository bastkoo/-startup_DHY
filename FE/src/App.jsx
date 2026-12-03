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
import MedicalReviews from './pages/MedicalReviews'
import AssignedBracelets from './pages/AssignedBracelets'
import './styles/assigned-bracelets.css'
import Information from './pages/Information'
import './styles/reviews-info.css'
import UsageAlerts from './components/UsageAlerts'
import PublicBracelet from './pages/PublicBracelet'
import AdminRenewals, { RenewalPayment } from './pages/Renewals'
import './styles/bracelets.css'
import './styles/usage.css'
import CartSyncNotice from './components/CartSyncNotice'
import { syncGuestCart } from './cartService'
import { GUEST_CART_EVENT, readGuestCart } from './guestCart'
import Checkout from './pages/Checkout'
import Orders from './pages/Orders'
import OrderDetail from './pages/OrderDetail'
import SePayTransactions from './pages/SePayTransactions'
import './styles/sepay.css'
import './App.css'
import './styles/store.css'
import './styles/product.css'
import './styles/orders.css'

export default function App() {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(Boolean(getToken()))
  const [sessionError, setSessionError] = useState('')
  const [sessionVersion, setSessionVersion] = useState(0)
  const [hash, setHash] = useState(window.location.hash)
  const publicToken = /^#\/v\/([^?]+)$/.exec(hash)?.[1]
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
    if (!getToken() || publicToken) return
    const controller = new AbortController()
    api('/auth/me', { signal: controller.signal }).then(async (result) => {
      if (controller.signal.aborted) return
      await synchronizeCart(result)
      if (!controller.signal.aborted && getToken()) setUser(result)
    }).catch((error) => {
      if (!controller.signal.aborted && getToken()) setSessionError(error.message)
    }).finally(() => { if (!controller.signal.aborted) setChecking(false) })
    return () => controller.abort()
  }, [sessionVersion, synchronizeCart, publicToken])
  function logout() { setToken(null); setUser(null); setSessionError(''); setCartSyncError(''); setCartSyncMessage(''); window.location.hash = '/home' }
  async function loggedIn(result) {
    setChecking(true)
    await synchronizeCart(result)
    if (getToken()) setUser(result)
    setChecking(false)
    const next = new URLSearchParams(hash.split('?')[1]).get('next') || hash.replace(/^#\/?/, '').split('?')[0]
    const validNext = next && /^(cart|checkout|my-orders|order\/\d+|renewal\/\d+|account|addresses|my-bracelets|product\/\d+)$/.test(next)
    window.location.hash = `/${validNext ? next : 'home'}`
  }
  const [path = '', query = ''] = hash.replace(/^#\/?/, '').split('?')
  const managedOrderId = /^manage-order\/(\d+)$/.exec(path)?.[1]
  const customerOrderId = /^order\/(\d+)$/.exec(path)?.[1]
  const customerRenewalId = /^renewal\/(\d+)$/.exec(path)?.[1]
  const managedRenewalId = /^manage-renewal\/(\d+)$/.exec(path)?.[1]
  const isAdmin = navigation.some((item) => item.id === path) || Boolean(managedOrderId) || Boolean(managedRenewalId)
  const privatePage = ['checkout', 'my-orders', 'account', 'addresses', 'my-bracelets'].includes(path) || Boolean(customerOrderId) || Boolean(customerRenewalId) || isAdmin
  const onCartChange = () => setCartVersion((value) => value + 1)
  const cartSyncNotice = user ? <CartSyncNotice error={cartSyncError} message={cartSyncMessage} busy={cartSyncBusy} onRetry={() => synchronizeCart(user)} onDismiss={() => setCartSyncMessage('')} /> : null
  if (publicToken) return <PublicBracelet key={publicToken} token={publicToken} />
  if (['privacy', 'guide', 'faq'].includes(path)) return <StoreLayout user={user} onLogout={logout} cartVersion={cartVersion}>{cartSyncNotice}{user ? <UsageAlerts key={user.id} userId={user.id} /> : null}<Information topic={path} /></StoreLayout>
  if (checking) return <main className="session-screen"><Loading /></main>
  if (sessionError) return <main className="session-screen"><Notice message={sessionError} retry={() => { setChecking(true); setSessionError(''); setSessionVersion((value) => value + 1) }} /><button className="button secondary" onClick={logout}>Quay lại đăng nhập</button></main>
  if ((!user && privatePage) || (path === 'login' && !user)) return <Login onLogin={loggedIn} />
  if (isAdmin && user?.role === 1) return <Layout user={user} page={managedRenewalId ? 'renewals' : managedOrderId ? 'orders' : path} onLogout={logout}>{cartSyncNotice}{user ? <UsageAlerts key={user.id} userId={user.id} /> : null}{managedRenewalId ? <RenewalPayment key={managedRenewalId} id={managedRenewalId} admin listQuery={new URLSearchParams(query).get('list') || ''} /> : managedOrderId ? <OrderDetail key={managedOrderId} id={managedOrderId} admin listQuery={new URLSearchParams(query).get('list') || ''} /> : path === 'sepay-payments' ? <SePayTransactions query={query} /> : path === 'orders' ? <Orders admin query={query} /> : path === 'renewals' ? <AdminRenewals query={query} /> : path === 'dashboard' ? <Dashboard /> : path === 'assigned-bracelets' ? <AssignedBracelets query={query} /> : path === 'medical-reviews' ? <MedicalReviews query={query} /> : path === 'promotions' ? <Promotions query={query} /> : path === 'bracelets' || path === 'users' ? <Collection key={path} kind={path} user={user} query={query} /> : <><div className="page-heading"><div><h1>{path === 'orders' ? 'Xử lý đơn hàng' : 'Gia hạn vòng'}</h1><p>Chức năng ở giai đoạn tiếp theo.</p></div></div><section className="panel"><Empty title="Chưa triển khai trong phiên bản này" action={<a href="#/dashboard" className="button secondary">Về tổng quan</a>}>Hiện bạn có thể quản lý danh mục vòng, chương trình giảm giá và tài khoản.</Empty></section></>}</Layout>
  const productId = /^product\/(\d+)$/.exec(path)?.[1]
  return <StoreLayout user={user} onLogout={logout} cartVersion={cartVersion}>{cartSyncNotice}{user ? <UsageAlerts key={user.id} userId={user.id} /> : null}{isAdmin ? <div className="store-container customer-page"><Empty title="Bạn không có quyền quản trị" action={<a href="#/home" className="button secondary">Về trang chủ</a>}>Chức năng này chỉ dành cho quản lý.</Empty></div> : customerRenewalId ? <RenewalPayment key={customerRenewalId} id={customerRenewalId} /> : path === 'cart' ? <Cart user={user} onCartChange={onCartChange} cartVersion={cartVersion} /> : path === 'checkout' ? <Checkout user={user} onCartChange={onCartChange} /> : path === 'my-orders' ? <Orders query={query} /> : customerOrderId ? <OrderDetail key={customerOrderId} id={customerOrderId} listQuery={new URLSearchParams(query).get('list') || ''} /> : path === 'account' ? <CustomerAccount user={user} onUserChange={setUser} /> : path === 'addresses' ? <Addresses returnTo={new URLSearchParams(query).get('next')} /> : path === 'my-bracelets' ? <MedicalProfiles key={query} query={query} /> : productId ? <ProductDetail key={productId} id={productId} user={user} onCartChange={onCartChange} /> : <StoreHome user={user} onCartChange={onCartChange} query={query} />}</StoreLayout>
}
