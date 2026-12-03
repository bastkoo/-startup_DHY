import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'

export default function useResource(path, version = 0, { keepPreviousData = false } = {}) {
  const [state, setState] = useState({ data: null, loading: true, error: '', key: '' })
  const [retry, setRetry] = useState(0)
  const reload = useCallback(() => setRetry((value) => value + 1), [])
  const key = JSON.stringify([path, retry, version])
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    api(path, { signal: controller.signal }).then((data) => {
      if (!controller.signal.aborted) setState({ data, loading: false, error: '', key })
    }).catch((error) => {
      if (!controller.signal.aborted) setState({ data: null, loading: false, error: error.message, key })
    })
    return () => controller.abort()
  }, [path, key])
  return { ...(!path ? { data: null, loading: false, error: '' } : state.key === key ? state : { data: keepPreviousData ? state.data : null, loading: true, error: '' }), reload }
}
