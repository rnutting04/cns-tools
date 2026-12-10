/** Submit flow for the request forms (kept apart from the components for fast refresh). */
import { useState } from 'react'
import { toast } from 'sonner'
import apiClient from '../../api/client'
import { useAuth } from '../../context/AuthContext'
import { isEmail } from '../../components/reminders/format'

export interface RequestSubmitted {
  subject: string
  sent_to: string[]
  receipt_to: string
  test: boolean
}

function errorText(err: unknown): string {
  const detail = (err as { response?: { data?: { detail?: unknown } } }).response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length) {
    const first = detail[0] as { msg?: string }
    if (first.msg) return first.msg.replace(/^Value error, /, '')
  }
  return 'Could not send the request. Please try again.'
}

/**
 * POST a form; tracks sending / error / the server's confirmation.
 *
 * Super admins get a test mode (on by default): the request goes only to the
 * addresses they choose, never the form's real recipients. Pages put
 * `testRecipients` into their payload as `test_recipients`.
 */
export function useRequestSubmit(url: string) {
  const { user } = useAuth()
  const isSuperAdmin = user?.role === 'super_admin'
  const [sending, setSending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<RequestSubmitted | null>(null)
  const [testOn, setTestOn] = useState(true)
  const [testTo, setTestTo] = useState(user?.email ?? '')

  const testList = testTo
    .split(/[,;\s]+/)
    .map((s) => s.trim())
    .filter(Boolean)
  const testing = isSuperAdmin && testOn
  const testValid = !testing || (testList.length > 0 && testList.every(isEmail))
  const testRecipients = testing ? testList : []

  const submit = async (body: unknown) => {
    setSending(true)
    setError(null)
    try {
      const { data } = await apiClient.post<RequestSubmitted>(url, body)
      setResult(data)
      toast.success(data.test ? 'Test request sent' : 'Request sent')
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
    isSuperAdmin,
    testOn,
    setTestOn,
    testTo,
    setTestTo,
    testValid,
    testRecipients,
  }
}

export type RequestSubmit = ReturnType<typeof useRequestSubmit>

export const isMoney = (v: string) => /^\d+(\.\d{1,2})?$/.test(v)
export const isWholeNumber = (v: string) => /^\d+$/.test(v)
