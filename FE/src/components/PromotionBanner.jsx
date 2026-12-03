import { useEffect, useRef, useState } from 'react'
import Icon from './Icon'
import { date, number } from '../format'
import '../styles/promotion.css'

export default function PromotionBanner({ programs }) {
  const bannerRef = useRef(null)
  const [paused, setPaused] = useState(false)
  const offers = (programs || []).filter((program) => program.active && program.tiers?.length)
  const tiers = offers.flatMap((program) => program.tiers)
  const hasOffers = tiers.length > 0
  useEffect(() => {
    const banner = bannerRef.current
    if (!hasOffers || !banner) return
    const visibility = () => banner.classList.toggle('offer-tab-hidden', document.hidden)
    visibility()
    document.addEventListener('visibilitychange', visibility)
    const observer = typeof IntersectionObserver !== 'undefined' ? new IntersectionObserver(([entry]) => {
      banner.classList.toggle('offer-in-view', entry.isIntersecting)
      if (entry.isIntersecting) banner.classList.add('offer-revealed')
    }, { threshold: 0.15 }) : null
    if (observer) observer.observe(banner)
    else banner.classList.add('offer-in-view', 'offer-revealed')
    return () => { observer?.disconnect(); document.removeEventListener('visibilitychange', visibility) }
  }, [hasOffers])
  if (!tiers.length) return null
  const best = [...tiers].sort((a, b) => b.percent - a.percent || a.min_quantity - b.min_quantity)[0]

  return (
    <section ref={bannerRef} className="offer-banner" data-motion-paused={paused || undefined} aria-labelledby="offer-heading">
      <div className="offer-highlight">
        <div className="offer-heading-row"><h3 id="offer-heading">Thêm vòng, thêm ưu đãi</h3><button className="offer-motion-toggle" type="button" onClick={() => setPaused(!paused)} aria-label={paused ? 'Tiếp tục hiệu ứng' : 'Tạm dừng hiệu ứng'} title={paused ? 'Tiếp tục hiệu ứng' : 'Tạm dừng hiệu ứng'}><Icon name={paused ? 'play' : 'pause'} size={16} /></button></div>
        <p className="offer-maximum">Giảm đến <strong>{number(best.percent)}<span>%</span></strong></p>
        <p className="offer-threshold">Khi mua từ <strong>{number(best.min_quantity)} vòng</strong></p>
        <a className="offer-cart-link" href="#/cart">Xem giỏ hàng<Icon name="arrow" size={18} /></a>
      </div>

      <div className="offer-programs" tabIndex={0} role="region" aria-label="Các chương trình giảm giá đang áp dụng">
        {offers.map((program) => <div className="offer-program" key={program.id}>
          <div className="offer-program-heading"><h4>{program.name}</h4><span>Đến hết {date(program.end_date)}</span></div>
          <ul className="offer-tiers">
            {[...program.tiers].sort((a, b) => a.min_quantity - b.min_quantity).map((tier, index) => <li key={tier.min_quantity} style={{ '--offer-tier-order': Math.min(index, 3) }}><span>Từ {number(tier.min_quantity)} vòng</span><strong>−{number(tier.percent)}<small>%</small></strong></li>)}
          </ul>
        </div>)}
        <p className="offer-rules"><Icon name="info" size={16} />Tính trên tổng số vòng trong giỏ. Áp dụng mức giảm cao nhất đủ điều kiện, không cộng dồn.</p>
      </div>
    </section>
  )
}
