import { AlertCircle } from 'lucide-react'

export default function ErrorMessage({ error, onRetry, onDismiss }) {
  if (!error) return null

  const message = typeof error === 'string' ? error : error.message
  const details = typeof error === 'object' && Array.isArray(error.details) ? error.details : null
  const isRetryable = typeof error === 'object' && error !== null && Boolean(error.code)

  return (
    <div
      role="alert"
      className="mt-6 rounded-xl border border-red-300 bg-red-50 p-4 text-red-900"
    >
      <div className="flex items-start gap-3">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-red-700" aria-hidden="true" />
        <div className="flex-1">
          <h2 className="text-sm font-semibold">Unable to complete request</h2>
          <p className="mt-1 text-sm text-red-800">{message}</p>
          {details && details.length > 0 && (
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-red-800">
              {details.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          )}
          {((onRetry && isRetryable) || onDismiss) && (
            <div className="mt-3 flex flex-wrap gap-2">
              {onRetry && isRetryable && (
                <button
                  type="button"
                  onClick={onRetry}
                  className="rounded-lg bg-red-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-red-800"
                >
                  Try again
                </button>
              )}
              {onDismiss && (
                <button
                  type="button"
                  onClick={onDismiss}
                  className="rounded-lg border border-red-300 bg-white px-3 py-1.5 text-xs font-medium text-red-900 hover:bg-red-100"
                >
                  Dismiss
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
