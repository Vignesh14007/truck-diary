import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, saveLogin } from '../api'
import type { TokenOut } from '../api'
import { Button, ErrorText, Field, PIN_PROPS } from '../ui'

export default function Signup() {
  const navigate = useNavigate()
  const [name, setName] = useState('')
  const [phone, setPhone] = useState('')
  const [pin, setPin] = useState('')
  const [companyName, setCompanyName] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const res = await api<TokenOut>('/auth/signup-owner', {
        method: 'POST',
        body: { name, phone, pin, company_name: companyName },
      })
      saveLogin(res.token, res.role)
      navigate('/owner', { replace: true })
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="mx-auto max-w-md p-4">
      <h1 className="py-6 text-2xl font-bold text-green-800">Owner sign up</h1>
      <form onSubmit={onSubmit} className="space-y-4">
        <Field label="Your name" required value={name} onChange={(e) => setName(e.target.value)} />
        <Field label="Phone" type="tel" inputMode="tel" autoComplete="tel" required value={phone} onChange={(e) => setPhone(e.target.value)} />
        <Field label="4-digit PIN" {...PIN_PROPS} value={pin} onChange={(e) => setPin(e.target.value.replace(/\D/g, ''))} />
        <Field label="Company name" required value={companyName} onChange={(e) => setCompanyName(e.target.value)} />
        <ErrorText message={error} />
        <Button type="submit" disabled={busy}>{busy ? 'Creating…' : 'Create account'}</Button>
      </form>
      <p className="mt-6 text-center text-base">
        Have an account?{' '}
        <Link to="/login" className="font-semibold text-green-800 underline">Log in</Link>
      </p>
    </main>
  )
}
