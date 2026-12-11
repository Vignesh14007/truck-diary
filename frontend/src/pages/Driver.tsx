import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, logout } from '../api'
import type { MyTruck } from '../api'
import { ErrorText } from '../ui'

export default function Driver() {
  const navigate = useNavigate()
  const [truck, setTruck] = useState<MyTruck | undefined>(undefined)
  const [error, setError] = useState('')

  useEffect(() => {
    api<MyTruck>('/my-truck')
      .then(setTruck)
      .catch((err) => setError((err as Error).message))
  }, [])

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

      <ErrorText message={error} />

      <section className="rounded-xl bg-gray-50 p-6 text-center">
        {truck === undefined && !error && <p className="text-gray-500">Loading…</p>}
        {truck === null && <p className="text-xl text-gray-700">No truck assigned yet</p>}
        {truck && (
          <p className="text-xl">
            Your truck: <span className="block pt-2 text-3xl font-bold text-green-800">{truck.number}</span>
          </p>
        )}
      </section>
    </main>
  )
}
