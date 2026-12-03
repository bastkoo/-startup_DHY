import { useState } from 'react'
import { api } from '../api'

export default function useAction() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  async function run(path, options, success = 'Đã lưu thay đổi.') {
    setBusy(true); setError(''); setMessage('')
    try { const result = await api(path, options); setMessage(success); return result ?? true }
    catch (err) { setError(err.message); return null }
    finally { setBusy(false) }
  }
  return { run, busy, error, message }
}
