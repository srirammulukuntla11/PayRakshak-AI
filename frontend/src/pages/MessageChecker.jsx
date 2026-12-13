import { useState } from 'react'
import { MessageSquareWarning, Trash2 } from 'lucide-react'
import CheckerCard from '../components/CheckerCard'
import ErrorMessage from '../components/ErrorMessage'
import LoadingState from '../components/LoadingState'
import RiskResult from '../components/RiskResult'
import { analyzeMessageApi } from '../services/api'

const MAX_LENGTH = 10000

const SAMPLE_PROMPTS = [
  {
    label: 'Load sample scam SMS',
    text: 'URGENT: Dear customer, your SBI bank account KYC has expired and will be blocked within 2 hours. Share your OTP or click http://bit.ly/verify-kyc-now to avoid suspension.',
  },
  {
    label: 'Load sample normal alert',
    text: 'Your monthly electricity bill statement for November is ready. Please log in directly through your official electricity board portal to view details.',
  },
]

export default function MessageChecker() {
  const [text, setText] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)

  const trimmedLength = text.trim().length

  async function handleSubmit(e) {
    e?.preventDefault?.()
    setError(null)

    if (!trimmedLength) {
      setError('Please paste or type a message before analyzing.')
      return
    }

    if (text.length > MAX_LENGTH) {
      setError(`Message is too long (${text.length} characters). Maximum allowed is ${MAX_LENGTH}.`)
      return
    }

    setLoading(true)
    setResult(null)
    try {
      const data = await analyzeMessageApi(text)
      setResult(data)
    } catch (err) {
      setError(err)
    } finally {
      setLoading(false)
    }
  }

  function handleReset() {
    setText('')
    setError(null)
    setResult(null)
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <CheckerCard
        title="Scam Message Checker"
        subtitle="Paste an SMS, WhatsApp, Telegram, or email message to inspect common fraud and social-engineering warning signs."
        icon={MessageSquareWarning}
      >
        <form onSubmit={handleSubmit} noValidate className="space-y-4">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label htmlFor="message-input" className="block text-sm font-semibold text-slate-900">
                Suspicious message text
              </label>
              <span className="text-xs text-slate-500">
                {text.length.toLocaleString()} / {MAX_LENGTH.toLocaleString()} characters
              </span>
            </div>
            <textarea
              id="message-input"
              rows={6}
              value={text}
              onChange={(e) => setText(e.target.value)}
              disabled={loading}
              placeholder="Paste the exact message text you received (avoid entering your own passwords, OTPs, or personal bank numbers)..."
              className="mt-2 w-full rounded-xl border border-slate-300 bg-white p-3.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-700 disabled:bg-slate-100"
            />
            <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap gap-2">
                {SAMPLE_PROMPTS.map((sample) => (
                  <button
                    key={sample.label}
                    type="button"
                    disabled={loading}
                    onClick={() => {
                      setText(sample.text)
                      setError(null)
                      setResult(null)
                    }}
                    className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                  >
                    {sample.label}
                  </button>
                ))}
              </div>
              {text && (
                <button
                  type="button"
                  disabled={loading}
                  onClick={handleReset}
                  className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-slate-900"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  Clear
                </button>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <p className="text-xs text-slate-500">
              Processed statelessly via rule-based heuristics. Text is not stored.
            </p>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center justify-center rounded-lg bg-blue-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? 'Analyzing message...' : 'Analyze Message'}
            </button>
          </div>
        </form>

        {loading && <LoadingState message="Checking message patterns and warning indicators..." />}
        <ErrorMessage error={error} onRetry={handleSubmit} onDismiss={() => setError(null)} />
        <RiskResult result={result} onReset={handleReset} />
      </CheckerCard>
    </div>
  )
}
