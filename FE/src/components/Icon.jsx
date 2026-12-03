const paths = {
  minus: 'M5 12h14',
  images: 'M8 3h13v13 M3 8h13v13H3z M3 17l4-4 4 4 2-2 3 3 M7 11h.01',
  cart: 'M3 3h2l3 12h10l3-9H6 M9 21h.01 M18 21h.01 M8 18h11',
  tag: 'M3 3h8l10 10-8 8L3 11z M7 7h.01',
  home: 'M3 10l9-7 9 7 M5 9v12h14V9 M9 21v-8h6v8',
  pin: 'M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0 M15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
  chevron: 'M6 9l6 6 6-6',
  dashboard: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  bracelet: 'M8 3h8l2 5v8l-2 5H8l-2-5V8z M9 9h6v6H9z',
  orders: 'M6 3h12v18l-3-2-3 2-3-2-3 2z M9 7h6 M9 11h6',
  renewal: 'M20 7v5h-5 M4 17v-5h5 M6 7a7 7 0 0 1 12-2l2 3 M4 16l2 3a7 7 0 0 0 12-2',
  users: 'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M16 3a4 4 0 0 1 0 8 M22 21v-2a4 4 0 0 0-3-3.87 M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
  logout: 'M9 21H4V3h5 M9 12h12 M17 8l4 4-4 4',
  plus: 'M12 5v14 M5 12h14', search: 'M21 21l-5-5 M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0',
  arrow: 'M5 12h14 M13 6l6 6-6 6', close: 'M6 6l12 12 M6 18 18 6',
  edit: 'M12 20H4v-8 M16 3l5 5-10 10-6 1 1-6z M14 5l5 5',
  trash: 'M3 6h18 M9 6V3h6v3 M5 6l1 15h12l1-15 M10 10v7 M14 10v7',
  lock: 'M5 11h14v10H5z M8 11V7a4 4 0 0 1 8 0v4',
  unlock: 'M5 11h14v10H5z M8 11V7a4 4 0 0 1 8 0',
  check: 'M5 12l4 4L19 6', menu: 'M3 6h18 M3 12h18 M3 18h18',
  money: 'M3 5h18v14H3z M7 9h.01 M17 15h.01 M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
  info: 'M12 11v6 M12 7h.01 M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0',
}

export default function Icon({ name, size = 20 }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name] || paths.info} /></svg>
}
