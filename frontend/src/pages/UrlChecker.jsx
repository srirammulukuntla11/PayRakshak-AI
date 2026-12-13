import { useState } from 'react'
import { Link2, Shield, Trash2 } from 'lucide-react'
import CheckerCard from '../components/CheckerCard'
import ErrorMessage from '../components/ErrorMessage'
import LoadingState from '../components/LoadingState'
import RiskResult from '../components/RiskResult'
import { analyzeUrlApi } from '../services/api'

const MAX_URL_LENGTH = 2048

const SAMPLE_URLS = [
  {
    label: 'Load suspicious URL sample',
    url: 'http://sbi-kyc-update.verify-login-portal.xyz:8080/login?redirect=https://example.org',
  },
  {
    label: 'Load standard HTTPS sample',
    url: 'https://www.npci.org.in/what-we-do/upi/product-overview',
  },
]

export default function UrlChecker() {
  const [url, setUrl] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)

  async function handleSubmit(e) {
    e?.preventDefault?.()
    setError(null)

    const trimmed = url.trim()
    if (!trimmed) {
      setError('Please enter a URL starting with http:// or https://.')
      return
    }
    if (trimmed.length > MAX_URL_LENGTH) {
      setError(`URL exceeds the maximum length of ${MAX_URL_LENGTH} characters.`)
      return
    }
    if (!/^https?:\/\//i.test(trimmed)) {
      setError('Please include http:// or https:// at the beginning of the URL.')
      return
    }

    setLoading(true)
    setResult(null)
    try {
      const data = await analyzeUrlApi(trimmed)
      setResult(data)
    } catch (err) {
      setError(err)
    } finally {
      setLoading(false)
    }
  }

  function handleReset() {
    setUrl('')
    setError(null)
    setResult(null)
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <CheckerCard
        title="URL Structural Checker"
        subtitle="Inspect a link for structural phishing signals without visiting, fetching, or opening the destination."
        icon={Link2}
      >
        <div className="mb-5 flex items-start gap-2.5 rounded-lg border border-teal-200 bg-teal-50 p-3.5 text-xs text-teal-950">
          <Shield className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
          <p>
            <strong>Offline inspection only:</strong> PayRakshak AI parses the URL text safely on
            the server and never opens, crawls, or sends requests to the submitted website.
          </p>
        </div>

        <form onSubmit={handleSubmit} noValidate className="space-y-4">
          <div>
            <label htmlFor="url-input" className="block text-sm font-semibold text-slate-900">
              Web link (HTTP or HTTPS)
            </label>
            <input
              id="url-input"
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              disabled={loading}
              placeholder="https://example.com/login"
              className="mt-2 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 font-mono text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-700 disabled:bg-slate-100"
            />
            <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap gap-2">
                {SAMPLE_URLS.map((sample) => (
                  <button
                    key={sample.label}
                    type="button"
                    disabled={loading}
                    onClick={() => {
                      setUrl(sample.url)
                      setError(null)
                      setResult(null)
                    }}
                    className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                  >
                    {sample.label}
                  </button>
                ))}
              </div>
              {url && (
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
              Maximum {MAX_URL_LENGTH} characters. Absence of warning signals does not prove safety.
            </p>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center justify-center rounded-lg bg-blue-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? 'Inspecting URL...' : 'Analyze URL'}
            </button>
          </div>
        </form>

        {loading && <LoadingState message="Inspecting URL structure offline..." />}
        <ErrorMessage error={error} onRetry={handleSubmit} onDismiss={() => setError(null)} />
        <RiskResult result={result} onReset={handleReset} />
      </CheckerCard>
    </div>
  )
}
