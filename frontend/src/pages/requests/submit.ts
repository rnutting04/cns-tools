/** Submit flow for the request forms (kept apart from the components for fast refresh). */
import { useState } from 'react'
import { toast } from 'sonner'
import apiClient from '../../api/client'

export interface RequestSubmitted {
  subject: string
  sent_to: string[]
  receipt_to: string
}

export function errorText(err: unknown): string {
  const detail = (err as { response?: { data?: { detail?: unknown } } }).response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length) {
    const first = detail[0] as { msg?: string }
    if (first.msg) return first.msg.replace(/^Value error, /, '')
  }
  return 'Could not send the request. Please try again.'
}

/** POST a form; tracks sending / error / the server's confirmation. */
export function useRequestSubmit(url: string) {
  const [sending, setSending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<RequestSubmitted | null>(null)

  const submit = async (body: unknown) => {
    setSending(true)
    setError(null)
    try {
      const { data } = await apiClient.post<RequestSubmitted>(url, body)
      setResult(data)
      toast.success('Request sent')
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (err) {
      setError(errorText(err))
    } finally {
      setSending(false)
    }
  }
  return {
    submit,
    sending,
    error,
    result,
    reset: () => setResult(null),
  }
}

export type RequestSubmit = ReturnType<typeof useRequestSubmit>

export const isMoney = (v: string) => /^\d+(\.\d{1,2})?$/.test(v)
export const isWholeNumber = (v: string) => /^\d+$/.test(v)
