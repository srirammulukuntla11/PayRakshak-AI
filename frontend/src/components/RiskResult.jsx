import {
  AlertTriangle,
  CheckCircle2,
  HelpCircle,
  Info,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react'

const RISK_META = {
  high: {
    label: 'High Risk',
    statusText: 'Multiple or severe warning signs detected',
    containerClass: 'border-red-300 bg-red-50 text-red-950',
    badgeClass: 'bg-red-700 text-white',
    Icon: ShieldAlert,
  },
  medium: {
    label: 'Medium Risk',
    statusText: 'Warning signs detected — verify independently',
    containerClass: 'border-amber-300 bg-amber-50 text-amber-950',
    badgeClass: 'bg-amber-700 text-white',
    Icon: AlertTriangle,
  },
  low: {
    label: 'Low Risk Signals',
    statusText: 'Few or no configured warnings found (not proof of safety)',
    containerClass: 'border-teal-300 bg-teal-50 text-teal-950',
    badgeClass: 'bg-teal-700 text-white',
    Icon: ShieldCheck,
  },
  unable_to_assess: {
    label: 'Unable to Assess / Inconclusive',
    statusText: 'Insufficient confidence or unavailable evidence — verify independently',
    containerClass: 'border-slate-300 bg-slate-100 text-slate-900',
    badgeClass: 'bg-slate-700 text-white',
    Icon: HelpCircle,
  },
}

const SEVERITY_BADGE = {
  high: 'border-red-300 bg-red-100 text-red-900',
  medium: 'border-amber-300 bg-amber-100 text-amber-900',
  low: 'border-slate-300 bg-slate-100 text-slate-800',
  info: 'border-blue-200 bg-blue-50 text-blue-900',
}

const ANALYSIS_TITLES = {
  message: 'Message Risk Assessment',
  url: 'URL Structural Assessment',
  payment_screenshot: 'Payment Screenshot Inspection',
  media: 'Media Manipulation Assessment',
}

export default function RiskResult({ result, onReset }) {
  if (!result) return null

  const meta = RISK_META[result.risk_level] || RISK_META.unable_to_assess
  const StatusIcon = meta.Icon
  const checkTitle = ANALYSIS_TITLES[result.analysis_type] || 'Risk Assessment'
  const metadata = result.metadata || {}
  const extractedFields = metadata.extracted_fields || {}
  const hasExtractedFields = Object.keys(extractedFields).length > 0

  return (
    <section
      aria-label="Analysis result"
      className="mt-8 space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-xs"
    >
      {/* Top Status Banner */}
      <div className={`rounded-xl border p-5 ${meta.containerClass}`}>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <StatusIcon className="mt-0.5 h-7 w-7 shrink-0" aria-hidden="true" />
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider opacity-80">
                {checkTitle}
              </p>
              <div className="mt-1 flex flex-wrap items-center gap-2.5">
                <span className={`inline-flex items-center rounded-md px-2.5 py-1 text-sm font-bold ${meta.badgeClass}`}>
                  {meta.label}
                </span>
                <span className="text-sm font-semibold">{meta.statusText}</span>
              </div>
            </div>
          </div>

          {typeof result.risk_score === 'number' && (
            <div className="rounded-lg border border-current/20 bg-white/80 px-3.5 py-2 text-right">
              <div className="text-xs font-medium text-slate-600">
                {result.score_type === 'heuristic'
                  ? 'Heuristic Score (not probability)'
                  : result.score_type === 'model'
                    ? 'Model Score (not probability)'
                    : 'Score'}
              </div>
              <div className="text-xl font-bold text-slate-900">
                {result.risk_score} <span className="text-sm font-normal text-slate-500">/ 100</span>
              </div>
            </div>
          )}
        </div>

        <p className="mt-4 text-sm leading-relaxed font-medium">{result.summary}</p>
      </div>

      {/* Mandatory Payment Warning */}
      {result.analysis_type === 'payment_screenshot' && (
        <div
          role="note"
          className="flex items-start gap-3 rounded-xl border-2 border-amber-400 bg-amber-50 p-4 text-amber-950"
        >
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" aria-hidden="true" />
          <div className="text-sm">
            <p className="font-bold">Important Payment Verification Notice</p>
            <p className="mt-0.5">
              A screenshot is not proof of payment. Verify the transaction in your official
              bank/payment app or account statement.
            </p>
          </div>
        </div>
      )}

      {/* URL Structural Breakdown */}
      {result.analysis_type === 'url' && metadata.hostname && (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
          <h2 className="text-sm font-semibold text-slate-900">
            Parsed URL Structure (inspected offline without visiting)
          </h2>
          <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <dt className="text-xs font-medium text-slate-500">Scheme</dt>
              <dd className="mt-0.5 font-mono font-semibold text-slate-900">{metadata.scheme}</dd>
            </div>
            <div className="sm:col-span-2">
              <dt className="text-xs font-medium text-slate-500">Host</dt>
              <dd className="mt-0.5 break-all font-mono font-semibold text-slate-900">
                {metadata.hostname}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-medium text-slate-500">Length / Query Params</dt>
              <dd className="mt-0.5 font-medium text-slate-900">
                {metadata.url_length} chars / {metadata.query_param_count} param(s)
              </dd>
            </div>
          </dl>
        </div>
      )}

      {/* OCR Extracted Details for Payment Screenshot */}
      {result.analysis_type === 'payment_screenshot' && (hasExtractedFields || metadata.extracted_text) && (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-slate-900">
              OCR Extracted Visibility Details
            </h2>
            {metadata.ocr_engine && (
              <span className="rounded bg-slate-200 px-2 py-0.5 text-xs font-medium text-slate-700">
                Engine: {metadata.ocr_engine}
              </span>
            )}
          </div>

          {hasExtractedFields && (
            <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-2">
              {extractedFields.detected_amounts && (
                <div>
                  <dt className="text-xs font-medium text-slate-500">Detected Amount(s)</dt>
                  <dd className="mt-0.5 font-semibold text-slate-900">
                    {extractedFields.detected_amounts.join(', ')}
                  </dd>
                </div>
              )}
              {extractedFields.transaction_reference && (
                <div>
                  <dt className="text-xs font-medium text-slate-500">Transaction / UTR Reference</dt>
                  <dd className="mt-0.5 font-mono font-semibold text-slate-900">
                    {extractedFields.transaction_reference}
                  </dd>
                </div>
              )}
              {extractedFields.status_mentions && (
                <div>
                  <dt className="text-xs font-medium text-slate-500">Status Wording</dt>
                  <dd className="mt-0.5 font-medium text-slate-900">
                    {extractedFields.status_mentions.join(', ')}
                  </dd>
                </div>
              )}
              {extractedFields.upi_ids && (
                <div>
                  <dt className="text-xs font-medium text-slate-500">UPI / VPA Mentions</dt>
                  <dd className="mt-0.5 break-all font-mono text-slate-900">
                    {extractedFields.upi_ids.join(', ')}
                  </dd>
                </div>
              )}
              {extractedFields.date_time_mentions && (
                <div>
                  <dt className="text-xs font-medium text-slate-500">Date / Time Mentions</dt>
                  <dd className="mt-0.5 font-medium text-slate-900">
                    {extractedFields.date_time_mentions.join(', ')}
                  </dd>
                </div>
              )}
            </dl>
          )}

          {metadata.extracted_text && (
            <details className="mt-3">
              <summary className="cursor-pointer text-xs font-semibold text-blue-800 hover:underline">
                View raw OCR text extracted from image
              </summary>
              <pre className="mt-2 max-h-48 overflow-auto rounded-lg border border-slate-200 bg-white p-3 text-xs whitespace-pre-wrap text-slate-700">
                {metadata.extracted_text}
              </pre>
            </details>
          )}
        </div>
      )}

      {/* Media / Deepfake Model Breakdown */}
      {result.analysis_type === 'media' && metadata.model_id && (
        <div className="space-y-4 rounded-lg border border-slate-200 bg-slate-50 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-slate-900">
              Media Inspection &amp; Model Details
            </h2>
            <span className="rounded bg-slate-200 px-2 py-0.5 text-xs font-medium text-slate-700">
              License: {metadata.model_license || 'MIT'}
            </span>
          </div>

          <dl className="grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
            <div className="sm:col-span-2">
              <dt className="text-xs font-medium text-slate-500">Model</dt>
              <dd className="mt-0.5 break-all font-mono text-xs font-semibold text-slate-900">
                {metadata.model_id}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-medium text-slate-500">Modality &amp; Dimensions</dt>
              <dd className="mt-0.5 font-medium text-slate-900">
                {metadata.media_kind || 'media'} {metadata.dimensions ? `(${metadata.dimensions})` : ''}
              </dd>
            </div>
            <div>
              <dt className="text-xs font-medium text-slate-500">Analysis Scope</dt>
              <dd className="mt-0.5 font-medium text-slate-900">
                {metadata.faces_detected > 0 || metadata.faces_detected_total > 0
                  ? 'Face-region + full-frame'
                  : 'Full-frame AI generation'}
              </dd>
            </div>

            {metadata.media_kind === 'image' && (
              <>
                <div>
                  <dt className="text-xs font-medium text-slate-500">Faces Detected</dt>
                  <dd className="mt-0.5 font-semibold text-slate-900">
                    {metadata.faces_detected ?? 0}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-medium text-slate-500">Full-Frame Score</dt>
                  <dd className="mt-0.5 font-semibold text-slate-900">
                    {metadata.full_frame_score ?? '—'} / 100
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-xs font-medium text-slate-500">Face-Region Score(s)</dt>
                  <dd className="mt-0.5 font-semibold text-slate-900">
                    {Array.isArray(metadata.face_region_scores) && metadata.face_region_scores.length > 0
                      ? metadata.face_region_scores.map((s) => `${s}/100`).join(', ')
                      : 'Not applicable (no frontal face detected)'}
                  </dd>
                </div>
              </>
            )}

            {metadata.media_kind === 'video' && (
              <>
                <div>
                  <dt className="text-xs font-medium text-slate-500">Sampled Frames</dt>
                  <dd className="mt-0.5 font-semibold text-slate-900">
                    {metadata.sampled_frames_count ?? 0} frame(s)
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-medium text-slate-500">Mean / Peak Score</dt>
                  <dd className="mt-0.5 font-semibold text-slate-900">
                    {metadata.mean_frame_score ?? '—'} / {metadata.peak_frame_score ?? '—'}
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-xs font-medium text-slate-500">Faces Observed in Sample</dt>
                  <dd className="mt-0.5 font-semibold text-slate-900">
                    {metadata.faces_detected_total ?? 0} total (max {metadata.max_faces_in_frame ?? 0} per frame)
                  </dd>
                </div>
              </>
            )}
          </dl>

          {Array.isArray(metadata.frame_assessments) && metadata.frame_assessments.length > 0 && (
            <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 bg-slate-100 text-slate-700">
                  <tr>
                    <th className="px-3 py-2 font-semibold">Frame</th>
                    <th className="px-3 py-2 font-semibold">Time</th>
                    <th className="px-3 py-2 font-semibold">Faces</th>
                    <th className="px-3 py-2 font-semibold">Full-Frame</th>
                    <th className="px-3 py-2 font-semibold">Face-Region</th>
                    <th className="px-3 py-2 font-semibold">Combined</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-800">
                  {metadata.frame_assessments.map((f) => (
                    <tr key={f.frame_index}>
                      <td className="px-3 py-2 font-mono">#{f.frame_index}</td>
                      <td className="px-3 py-2">{f.timestamp_sec}s</td>
                      <td className="px-3 py-2">{f.faces_detected}</td>
                      <td className="px-3 py-2">{f.full_frame_score}/100</td>
                      <td className="px-3 py-2">
                        {typeof f.face_region_score === 'number' ? `${f.face_region_score}/100` : '—'}
                      </td>
                      <td className="px-3 py-2 font-semibold">{f.frame_score}/100</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Detected Indicators */}
      <div>
        <h2 className="text-base font-semibold text-slate-900">
          Detected Indicators ({result.indicators?.length || 0})
        </h2>
        {result.indicators && result.indicators.length > 0 ? (
          <ul className="mt-3 space-y-2.5">
            {result.indicators.map((ind) => (
              <li
                key={ind.code}
                className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-slate-900">{ind.label}</span>
                  <span
                    className={`rounded border px-2 py-0.5 text-xs font-semibold uppercase ${
                      SEVERITY_BADGE[ind.severity] || SEVERITY_BADGE.info
                    }`}
                  >
                    {ind.severity}
                  </span>
                </div>
                <p className="mt-1 text-sm text-slate-600">{ind.description}</p>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-2 rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-sm text-slate-600">
            No configured warning indicators matched this submission. Absence of indicators does not
            guarantee authenticity or safety.
          </p>
        )}
      </div>

      {/* Recommended Actions */}
      {result.recommendations && result.recommendations.length > 0 && (
        <div className="rounded-lg border border-blue-200 bg-blue-50/60 p-4">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <CheckCircle2 className="h-5 w-5 text-blue-800" aria-hidden="true" />
            Recommended Next Steps
          </h2>
          <ul className="mt-2.5 list-disc space-y-1.5 pl-5 text-sm text-slate-800">
            {result.recommendations.map((rec, idx) => (
              <li key={idx}>{rec}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Limitations */}
      {result.limitations && result.limitations.length > 0 && (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-800">
            <Info className="h-4 w-4 text-slate-600" aria-hidden="true" />
            Assessment Limitations &amp; Caveats
          </h2>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-xs leading-relaxed text-slate-600">
            {result.limitations.map((lim, idx) => (
              <li key={idx}>{lim}</li>
            ))}
          </ul>
        </div>
      )}

      {onReset && (
        <div className="flex justify-end border-t border-slate-100 pt-4">
          <button
            type="button"
            onClick={onReset}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <RotateCcw className="h-4 w-4" aria-hidden="true" />
            Check another item
          </button>
        </div>
      )}
    </section>
  )
}
