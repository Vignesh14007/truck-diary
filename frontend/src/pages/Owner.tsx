import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, logout } from '../api'
import type { Driver, Truck } from '../api'
import { Button, ErrorText, Field, PIN_PROPS } from '../ui'

export default function Owner() {
  const navigate = useNavigate()
  const [drivers, setDrivers] = useState<Driver[]>([])
  const [trucks, setTrucks] = useState<Truck[]>([])
  const [loadError, setLoadError] = useState('')

  const load = useCallback(async () => {
    try {
      const [d, t] = await Promise.all([api<Driver[]>('/drivers'), api<Truck[]>('/trucks')])
      setDrivers(d)
      setTrucks(t)
      setLoadError('')
    } catch (err) {
      setLoadError((err as Error).message)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  // Driver form
  const [dName, setDName] = useState('')
  const [dPhone, setDPhone] = useState('')
  const [dPin, setDPin] = useState('')
  const [dError, setDError] = useState('')
  const [dBusy, setDBusy] = useState(false)

  async function addDriver(e: FormEvent) {
    e.preventDefault()
    setDError('')
    setDBusy(true)
    try {
      await api('/drivers', { method: 'POST', body: { name: dName, phone: dPhone, pin: dPin } })
      setDName('')
      setDPhone('')
      setDPin('')
      await load()
    } catch (err) {
      setDError((err as Error).message)
    } finally {
      setDBusy(false)
    }
  }

  // Truck form
  const [tNumber, setTNumber] = useState('')
  const [tDriver, setTDriver] = useState('')
  const [tError, setTError] = useState('')
  const [tBusy, setTBusy] = useState(false)

  async function addTruck(e: FormEvent) {
    e.preventDefault()
    setTError('')
    setTBusy(true)
    try {
      await api('/trucks', {
        method: 'POST',
        body: { number: tNumber, driver_id: tDriver ? Number(tDriver) : null },
      })
      setTNumber('')
      setTDriver('')
      await load()
    } catch (err) {
      setTError((err as Error).message)
    } finally {
      setTBusy(false)
    }
  }

  const assigned = new Set(trucks.map((t) => t.driver_id).filter((id) => id !== null))
  const freeDrivers = drivers.filter((d) => !assigned.has(d.id))

  function onLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <main className="mx-auto max-w-md space-y-8 p-4">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-green-800">TruckDiary 🚚</h1>
        <button onClick={onLogout} className="h-12 rounded-lg border border-gray-300 px-4 text-base font-medium">
          Log out
        </button>
      </header>

      <ErrorText message={loadError} />

      <section className="space-y-4">
        <h2 className="text-xl font-semibold">Drivers</h2>
        <form onSubmit={addDriver} className="space-y-3 rounded-xl bg-gray-50 p-4">
          <Field label="Driver name" required value={dName} onChange={(e) => setDName(e.target.value)} />
          <Field label="Driver phone" type="tel" inputMode="tel" required value={dPhone} onChange={(e) => setDPhone(e.target.value)} />
          <Field label="Driver 4-digit PIN" {...PIN_PROPS} value={dPin} onChange={(e) => setDPin(e.target.value.replace(/\D/g, ''))} />
          <ErrorText message={dError} />
          <Button type="submit" disabled={dBusy}>{dBusy ? 'Adding…' : 'Add driver'}</Button>
        </form>
        {drivers.length === 0 ? (
          <p className="text-gray-500">No drivers yet.</p>
        ) : (
          <ul className="divide-y rounded-xl border">
            {drivers.map((d) => (
              <li key={d.id} className="flex justify-between p-4 text-base">
                <span className="font-medium">{d.name}</span>
                <span className="text-gray-600">{d.phone}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="space-y-4">
        <h2 className="text-xl font-semibold">Trucks</h2>
        <form onSubmit={addTruck} className="space-y-3 rounded-xl bg-gray-50 p-4">
          <Field label="Truck number" placeholder="TN 01 AB 1234" required value={tNumber} onChange={(e) => setTNumber(e.target.value)} />
          <label className="block">
            <span className="mb-1 block text-sm font-medium text-gray-700">Driver</span>
            <select
              className="block h-12 w-full rounded-lg border border-gray-300 bg-white px-3 text-lg"
              value={tDriver}
              onChange={(e) => setTDriver(e.target.value)}
            >
              <option value="">No driver</option>
              {freeDrivers.map((d) => (
                <option key={d.id} value={d.id}>{d.name}</option>
              ))}
            </select>
          </label>
          <ErrorText message={tError} />
          <Button type="submit" disabled={tBusy}>{tBusy ? 'Adding…' : 'Add truck'}</Button>
        </form>
        {trucks.length === 0 ? (
          <p className="text-gray-500">No trucks yet.</p>
        ) : (
          <ul className="divide-y rounded-xl border">
            {trucks.map((t) => (
              <li key={t.id} className="flex justify-between p-4 text-base">
                <span className="font-semibold">{t.number}</span>
                <span className={t.driver_name ? 'text-gray-800' : 'text-gray-400'}>
                  {t.driver_name ?? 'No driver'}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  )
}
