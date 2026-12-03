import { useEffect } from 'react'

export default function useScrollReveal(rootRef) {
  useEffect(() => {
    const root = rootRef.current
    if (!root || typeof IntersectionObserver === 'undefined') return
    const preference = window.matchMedia('(prefers-reduced-motion: reduce)')
    const pending = new Set()
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue
        entry.target.classList.add('is-revealed')
        observer.unobserve(entry.target)
        pending.delete(entry.target)
      }
    }, { threshold: 0.08, rootMargin: '0px 0px -24px 0px' })

    function scan() {
      for (const element of pending) {
        if (!root.contains(element)) { observer.unobserve(element); pending.delete(element) }
      }
      if (preference.matches) return
      for (const element of root.querySelectorAll('[data-reveal]:not(.is-revealed)')) {
        if (!pending.has(element)) { pending.add(element); observer.observe(element) }
      }
    }

    function changePreference() {
      if (preference.matches) { observer.disconnect(); pending.clear() }
      else scan()
    }

    scan()
    // Also observe product cards loaded asynchronously or changed by pagination.
    const mutations = new MutationObserver(scan)
    mutations.observe(root, { childList: true, subtree: true })
    preference.addEventListener('change', changePreference)
    return () => { observer.disconnect(); mutations.disconnect(); preference.removeEventListener('change', changePreference) }
  }, [rootRef])
}
