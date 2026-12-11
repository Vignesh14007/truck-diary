import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, saveLogin } from '../api'
import type { TokenOut } from '../api'
import { Button, ErrorText, Field, PIN_PROPS } from '../ui'

export default function Login() {
  const navigate = useNavigate()
  const [phone, setPhone] = useState('')
  const [pin, setPin] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const res = await api<TokenOut>('/auth/login', { method: 'POST', body: { phone, pin } })
      saveLogin(res.token, res.role)
      navigate(res.role === 'owner' ? '/owner' : '/driver', { replace: true })
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto max-w-md p-4">
      <h1 className="py-6 text-3xl font-bold text-green-800">TruckDiary 🚚</h1>
      <form onSubmit={onSubmit} className="space-y-4">
        <Field label="Phone" type="tel" inputMode="tel" autoComplete="tel" required value={phone} onChange={(e) => setPhone(e.target.value)} />
        <Field label="4-digit PIN" {...PIN_PROPS} value={pin} onChange={(e) => setPin(e.target.value.replace(/\D/g, ''))} />
        <ErrorText message={error} />
        <Button type="submit" disabled={busy}>{busy ? 'Logging in…' : 'Log in'}</Button>
      </form>
      <p className="mt-6 text-center text-base">
        New owner?{' '}
        <Link to="/signup" className="font-semibold text-green-800 underline">Create an account</Link>
      </p>
    </main>
  )
}
