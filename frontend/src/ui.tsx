import type { ButtonHTMLAttributes, InputHTMLAttributes } from 'react'

export function Field({ label, ...props }: { label: string } & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium text-gray-700">{label}</span>
      <input
        className="block h-12 w-full rounded-lg border border-gray-300 px-3 text-lg focus:border-green-700 focus:outline-none focus:ring-2 focus:ring-green-700/30"
        {...props}
      />
    </label>
  )
}

export function Button({ className = '', ...props }: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={`h-12 w-full rounded-lg bg-green-800 px-4 text-lg font-semibold text-white active:bg-green-900 disabled:opacity-60 ${className}`}
      {...props}
    />
  )
}

export function ErrorText({ message }: { message: string }) {
  if (!message) return null
  return (
    <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
      {message}
    </p>
  )
}

export const PIN_PROPS = {
  type: 'password',
  inputMode: 'numeric',
  pattern: '\\d{4}',
  maxLength: 4,
  minLength: 4,
  autoComplete: 'off',
  required: true,
} as const
