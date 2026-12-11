const API_URL = import.meta.env.VITE_API_URL as string

const TOKEN_KEY = 'td_token'
const ROLE_KEY = 'td_role'

export type Role = 'owner' | 'driver'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function getRole(): Role | null {
  const role = localStorage.getItem(ROLE_KEY)
  return role === 'owner' || role === 'driver' ? role : null
}

export function saveLogin(token: string, role: Role) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(ROLE_KEY, role)
}

export function logout() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(ROLE_KEY)
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

function errorMessage(data: unknown, fallback: string): string {
  if (data && typeof data === 'object' && 'detail' in data) {
    const detail = (data as { detail: unknown }).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail) && detail[0]?.msg) {
      const field = detail[0].loc?.[detail[0].loc.length - 1]
      return field ? `${field}: ${detail[0].msg}` : detail[0].msg
    }
  }
  return fallback
}

export async function api<T>(path: string, options: { method?: string; body?: unknown } = {}): Promise<T> {
  const headers: Record<string, string> = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'

  const res = await fetch(`${API_URL}${path}`, {
    method: options.method ?? 'GET',
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  })

  const data = await res.json().catch(() => null)
  if (!res.ok) {
    if (res.status === 401 && token) {
      logout()
      window.location.assign('/login')
    }
    throw new ApiError(res.status, errorMessage(data, `Request failed (${res.status})`))
  }
  return data as T
}

export type TokenOut = { token: string; role: Role }
export type Driver = { id: number; name: string; phone: string }
export type Truck = { id: number; number: string; driver_id: number | null; driver_name: string | null }
export type MyTruck = { id: number; number: string } | null
