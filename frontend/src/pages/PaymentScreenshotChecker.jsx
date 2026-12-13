import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, FileImage, Upload, X } from 'lucide-react'
import CheckerCard from '../components/CheckerCard'
import ErrorMessage from '../components/ErrorMessage'
import LoadingState from '../components/LoadingState'
import RiskResult from '../components/RiskResult'
import { analyzePaymentScreenshotApi } from '../services/api'

const MAX_UPLOAD_MB = 5
const MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
const ACCEPTED_TYPES = new Set(['image/png', 'image/jpeg', 'image/webp'])

export default function PaymentScreenshotChecker() {
  const fileInputRef = useRef(null)
  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [expectedAmount, setExpectedAmount] = useState('')
  const [isDragging, setIsDragging] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)

  useEffect(() => {
    if (!selectedFile) {
      setPreviewUrl(null)
      return undefined
    }
    const objectUrl = URL.createObjectURL(selectedFile)
    setPreviewUrl(objectUrl)
    return () => URL.revokeObjectURL(objectUrl)
  }, [selectedFile])

  function handleFileChange(file) {
    setError(null)
    setResult(null)
    if (!file) {
      setSelectedFile(null)
      return
    }
    const hasAcceptedMime = ACCEPTED_TYPES.has(file.type)
    const hasAcceptedExt = !file.type && /\.(png|jpe?g|webp)$/i.test(file.name)
    if (!hasAcceptedMime && !hasAcceptedExt) {
      setError('Unsupported file type. Please choose a PNG, JPEG, or WEBP screenshot image.')
      setSelectedFile(null)
      return
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setError(`File exceeds the ${MAX_UPLOAD_MB} MB upload limit.`)
      setSelectedFile(null)
      return
    }
    setSelectedFile(file)
  }

  async function handleSubmit(e) {
    e?.preventDefault?.()
    setError(null)

    if (!selectedFile) {
      setError('Please select a payment screenshot image (PNG, JPEG, or WEBP) to inspect.')
      return
    }

    if (expectedAmount.trim() !== '') {
      const parsed = Number(expectedAmount.trim())
      if (!Number.isFinite(parsed) || parsed <= 0 || parsed > 10000000) {
        setError('Expected amount must be a positive number up to 10,000,000.')
        return
      }
    }

    setLoading(true)
    setResult(null)
    try {
      const data = await analyzePaymentScreenshotApi(selectedFile, expectedAmount)
      setResult(data)
    } catch (err) {
      setError(err)
    } finally {
      setLoading(false)
    }
  }

  function handleReset() {
    setSelectedFile(null)
    setExpectedAmount('')
    setError(null)
    setResult(null)
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <CheckerCard
        title="Payment Screenshot Inspector"
        subtitle="Extract visible text via OCR and flag missing references, non-completed statuses, or expected amount mismatches."
        icon={FileImage}
      >
        <div
          role="note"
          className="mb-5 flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950"
        >
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" aria-hidden="true" />
          <p>
            <strong>A screenshot is not proof of payment.</strong> Verify the transaction in your
            official bank/payment app or account statement. OCR cannot confirm settlement or detect
            every edited image.
          </p>
        </div>

        <form onSubmit={handleSubmit} noValidate className="space-y-5">
          <div>
            <label htmlFor="screenshot-input" className="block text-sm font-semibold text-slate-900">
              Upload screenshot image (PNG, JPEG, WEBP — max {MAX_UPLOAD_MB} MB)
            </label>
            <div
              onDragOver={(e) => {
                e.preventDefault()
                if (!loading) setIsDragging(true)
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={(e) => {
                e.preventDefault()
                setIsDragging(false)
                if (loading) return
                const dropped = e.dataTransfer?.files?.[0] || null
                if (dropped) handleFileChange(dropped)
              }}
              className={`mt-2 rounded-xl border-2 border-dashed p-5 text-center transition-colors ${
                isDragging ? 'border-blue-700 bg-blue-50' : 'border-slate-300 bg-slate-50'
              }`}
            >
              <input
                ref={fileInputRef}
                id="screenshot-input"
                type="file"
                accept="image/png,image/jpeg,image/webp"
                disabled={loading}
                onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
                className="sr-only"
              />
              {!selectedFile ? (
                <div className="space-y-2">
                  <Upload className="mx-auto h-8 w-8 text-slate-400" aria-hidden="true" />
                  <p className="text-sm text-slate-600">
                    Drag and drop a screenshot here, or choose from your device
                  </p>
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() => fileInputRef.current?.click()}
                    className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-100"
                  >
                    Select image file
                  </button>
                </div>
              ) : (
                <div className="flex flex-col items-center gap-3 sm:flex-row sm:justify-between sm:text-left">
                  <div className="flex min-w-0 items-center gap-3">
                    {previewUrl && (
                      <img
                        src={previewUrl}
                        alt="Selected payment screenshot preview"
                        className="h-16 w-16 shrink-0 rounded-lg border border-slate-200 object-cover"
                      />
                    )}
                    <div className="min-w-0">
                      <p className="break-all text-sm font-semibold text-slate-900">{selectedFile.name}</p>
                      <p className="text-xs text-slate-500">
                        {(selectedFile.size / 1024).toFixed(1)} KB • {selectedFile.type || 'image'}
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() => handleFileChange(null)}
                    className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                  >
                    <X className="h-3.5 w-3.5" aria-hidden="true" />
                    Remove
                  </button>
                </div>
              )}
            </div>
          </div>

          <div>
            <label htmlFor="expected-amount" className="block text-sm font-semibold text-slate-900">
              Expected amount (optional)
            </label>
            <input
              id="expected-amount"
              type="number"
              step="0.01"
              min="0.01"
              value={expectedAmount}
              onChange={(e) => setExpectedAmount(e.target.value)}
              disabled={loading}
              placeholder="e.g., 1500"
              className="mt-1.5 w-full max-w-xs rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-700 disabled:bg-slate-100"
            />
            <p className="mt-1 text-xs text-slate-500">
              If provided, PayRakshak AI compares your expected amount with any reliably extracted
              currency amount.
            </p>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <p className="text-xs text-slate-500">
              Uploaded files are validated, processed in temporary storage, and deleted immediately.
            </p>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center justify-center rounded-lg bg-blue-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? 'Running OCR inspection...' : 'Inspect Screenshot'}
            </button>
          </div>
        </form>

        {loading && <LoadingState message="Validating image and running OCR text extraction..." />}
        <ErrorMessage error={error} onRetry={handleSubmit} onDismiss={() => setError(null)} />
        <RiskResult result={result} onReset={handleReset} />
      </CheckerCard>
    </div>
  )
}
