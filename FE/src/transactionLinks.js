export function listHref(route, query = '', page) {
  const params = new URLSearchParams(query)
  if (page !== undefined) params.set('page', String(page))
  const suffix = params.toString()
  return `#/${route}${suffix ? `?${suffix}` : ''}`
}

export function detailHref(route, id, query = '') {
  return `#/${route}/${id}${query ? `?${new URLSearchParams({ list: query })}` : ''}`
}
