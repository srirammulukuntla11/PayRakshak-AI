import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, Info, Upload, Video, X } from 'lucide-react'
import CheckerCard from '../components/CheckerCard'
import ErrorMessage from '../components/ErrorMessage'
import LoadingState from '../components/LoadingState'
import RiskResult from '../components/RiskResult'
import { analyzeMediaApi } from '../services/api'

const MAX_IMAGE_MB = 10
const MAX_VIDEO_MB = 25
const MAX_IMAGE_BYTES = MAX_IMAGE_MB * 1024 * 1024
const MAX_VIDEO_BYTES = MAX_VIDEO_MB * 1024 * 1024

const ACCEPTED_IMAGE_TYPES = new Set(['image/png', 'image/jpeg', 'image/webp'])
const ACCEPTED_VIDEO_TYPES = new Set(['video/mp4', 'video/quicktime', 'video/webm', 'video/x-msvideo'])

function classifyMediaFile(file) {
  if (!file) return null
  if (ACCEPTED_IMAGE_TYPES.has(file.type)) return 'image'
  if (ACCEPTED_VIDEO_TYPES.has(file.type)) return 'video'
  if (!file.type) {
    if (/\.(png|jpe?g|webp)$/i.test(file.name)) return 'image'
    if (/\.(mp4|mov|webm|avi)$/i.test(file.name)) return 'video'
  }
  return null
}

export default function MediaChecker() {
  const fileInputRef = useRef(null)
  const [selectedFile, setSelectedFile] = useState(null)
  const [mediaKind, setMediaKind] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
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
      setMediaKind(null)
      return
    }

    const kind = classifyMediaFile(file)
    if (!kind) {
      setError(
        'Unsupported media format. Upload a PNG, JPEG, or WEBP image, or an MP4, MOV, WEBM, or AVI video.'
      )
      setSelectedFile(null)
      setMediaKind(null)
      return
    }

    const limitBytes = kind === 'image' ? MAX_IMAGE_BYTES : MAX_VIDEO_BYTES
    const limitMb = kind === 'image' ? MAX_IMAGE_MB : MAX_VIDEO_MB
    if (file.size > limitBytes) {
      setError(`Selected ${kind} exceeds the ${limitMb} MB upload limit.`)
      setSelectedFile(null)
      setMediaKind(null)
      return
    }

    setSelectedFile(file)
    setMediaKind(kind)
  }

  async function handleSubmit(e) {
    e?.preventDefault?.()
    setError(null)

    if (!selectedFile) {
      setError('Please select an image or video file to inspect.')
      return
    }

    setLoading(true)
    setResult(null)
    try {
      const data = await analyzeMediaApi(selectedFile)
      setResult(data)
    } catch (err) {
      setError(err)
    } finally {
      setLoading(false)
    }
  }

  function handleReset() {
    setSelectedFile(null)
    setMediaKind(null)
    setError(null)
    setResult(null)
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <CheckerCard
        title="Image & Video Deepfake Checker"
        subtitle="Inspect photos and videos for synthetic or manipulation indicators using an open-licensed ViT ONNX model and face-region sampling."
        icon={Video}
      >
        <div
          role="note"
          className="mb-5 flex items-start gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950"
        >
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" aria-hidden="true" />
          <div className="space-y-1">
            <p className="font-bold">Probabilistic Decision Support — Not Definitive Proof</p>
            <p>
              Model scores are not calibrated probabilities and never guarantee that media is
              definitely real or fake. Detection can miss unfamiliar manipulation methods, heavy
              compression, or audio-only deepfakes.
            </p>
          </div>
        </div>

        <div className="mb-5 flex items-start gap-2.5 rounded-lg border border-blue-200 bg-blue-50/70 p-3.5 text-xs text-slate-800">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue-800" aria-hidden="true" />
          <p>
            <strong>Model Info:</strong>{' '}
            <code className="rounded bg-white px-1 py-0.5 font-mono text-[11px] text-slate-900">
              buildborderless/CommunityForensics-DeepfakeDet-ViT
            </code>{' '}
            (MIT License, ONNX Runtime CPU). Combines full-frame AI-generation checks with OpenCV
            face detection to inspect detected face crops separately from full-scene generation cues.
          </p>
        </div>

        <form onSubmit={handleSubmit} noValidate className="space-y-5">
          <div>
            <label htmlFor="media-input" className="block text-sm font-semibold text-slate-900">
              Upload image (PNG, JPEG, WEBP — max {MAX_IMAGE_MB} MB) or video (MP4, MOV, WEBM, AVI —
              max {MAX_VIDEO_MB} MB)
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
                id="media-input"
                type="file"
                accept="image/png,image/jpeg,image/webp,video/mp4,video/quicktime,video/webm,video/x-msvideo"
                disabled={loading}
                onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
                className="sr-only"
              />
              {!selectedFile ? (
                <div className="space-y-2">
                  <Upload className="mx-auto h-8 w-8 text-slate-400" aria-hidden="true" />
                  <p className="text-sm text-slate-600">
                    Drag and drop an image or video here, or select a file from your device
                  </p>
                  <button
                    type="button"
                    disabled={loading}
                    onClick={() => fileInputRef.current?.click()}
                    className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-100"
                  >
                    Select image or video
                  </button>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="flex flex-col items-center gap-3 sm:flex-row sm:justify-between sm:text-left">
                    <div className="min-w-0">
                      <p className="break-all text-sm font-semibold text-slate-900">
                        {selectedFile.name}
                      </p>
                      <p className="text-xs text-slate-500">
                        {mediaKind === 'video' ? 'Video' : 'Image'} •{' '}
                        {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB •{' '}
                        {selectedFile.type || mediaKind}
                      </p>
                    </div>
                    <button
                      type="button"
                      disabled={loading}
                      onClick={handleReset}
                      className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                    >
                      <X className="h-3.5 w-3.5" aria-hidden="true" />
                      Remove
                    </button>
                  </div>

                  {previewUrl && mediaKind === 'image' && (
                    <div className="flex justify-center rounded-lg border border-slate-200 bg-white p-2">
                      <img
                        src={previewUrl}
                        alt="Selected media preview"
                        className="max-h-64 w-auto rounded object-contain"
                      />
                    </div>
                  )}

                  {previewUrl && mediaKind === 'video' && (
                    <div className="flex justify-center rounded-lg border border-slate-200 bg-black p-2">
                      <video
                        src={previewUrl}
                        controls
                        className="max-h-64 w-full max-w-md rounded"
                      />
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <p className="text-xs text-slate-500">
              Processed statelessly on CPU. Uploaded files are deleted immediately after analysis.
            </p>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center justify-center rounded-lg bg-blue-900 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading
                ? mediaKind === 'video'
                  ? 'Sampling frames & analyzing...'
                  : 'Analyzing media...'
                : 'Analyze Media'}
            </button>
          </div>
        </form>

        {loading && (
          <LoadingState
            message={
              mediaKind === 'video'
                ? 'Extracting keyframes, detecting faces, and running ONNX model inference...'
                : 'Detecting faces and running ONNX deepfake model inference...'
            }
          />
        )}
        <ErrorMessage error={error} onRetry={handleSubmit} onDismiss={() => setError(null)} />
        <RiskResult result={result} onReset={handleReset} />
      </CheckerCard>
    </div>
  )
}
