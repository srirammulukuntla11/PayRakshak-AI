import { Loader2 } from 'lucide-react'

export default function LoadingState({ message = 'Analyzing content securely...' }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="mt-6 flex items-center gap-3 rounded-xl border border-blue-200 bg-blue-50 p-4 text-blue-900"
    >
      <Loader2 className="h-5 w-5 shrink-0 animate-spin" aria-hidden="true" />
      <p className="text-sm font-medium">{message}</p>
    </div>
  )
}
