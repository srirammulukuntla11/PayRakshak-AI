const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '')

const DEFAULT_TIMEOUT_MS = 30000

export class ApiError extends Error {
  constructor(message, { code = 'API_ERROR', status = 0, details = null, analysisPayload = null } = {}) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
    this.details = details
    this.analysisPayload = analysisPayload
  }
}

async function requestJson(path, options = {}) {
  const controller = new AbortController()
  const timeoutMs = options.timeoutMs || DEFAULT_TIMEOUT_MS
  const timer = setTimeout(() => controller.abort(), timeoutMs)

  try {
    const url = `${API_BASE_URL}${path}`
    const response = await fetch(url, {
      ...options,
      signal: controller.signal,
    })

    let data = null
    try {
      data = await response.json()
    } catch {
      data = null
    }

    // Some endpoints (e.g. 503 OCR unavailable, 501 media gate) return a valid AnalysisResponse
    if (data && typeof data === 'object' && 'analysis_type' in data && 'risk_level' in data) {
      if (response.ok || data.status === 'unavailable' || data.status === 'error') {
        return data
      }
    }

    if (!response.ok) {
      const errorMessage =
        (data && (data.message || data.detail)) ||
        `Request failed with status ${response.status}.`
      throw new ApiError(errorMessage, {
        code: (data && data.code) || 'HTTP_ERROR',
        status: response.status,
        details: (data && data.details) || null,
      })
    }

    return data
  } catch (err) {
    if (err instanceof ApiError) {
      throw err
    }
    if (err && err.name === 'AbortError') {
      throw new ApiError(
        'The request timed out before the server responded. Please try again.',
        { code: 'TIMEOUT' }
      )
    }
    throw new ApiError(
      'Unable to reach the PayRakshak AI analysis service. Ensure the backend server is running and try again.',
      { code: 'NETWORK_ERROR' }
    )
  } finally {
    clearTimeout(timer)
  }
}

export function fetchHealth() {
  return requestJson('/api/health', { method: 'GET', timeoutMs: 8000 })
}

export function analyzeMessageApi(text) {
  return requestJson('/api/analyze/message', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
}

export function analyzeUrlApi(url) {
  return requestJson('/api/analyze/url', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  })
}

export function analyzePaymentScreenshotApi(file, expectedAmount = '') {
  const formData = new FormData()
  formData.append('file', file)
  if (expectedAmount !== '' && expectedAmount !== null && expectedAmount !== undefined) {
    formData.append('expected_amount', String(expectedAmount).trim())
  }
  return requestJson('/api/analyze/payment-screenshot', {
    method: 'POST',
    body: formData,
    timeoutMs: 45000,
  })
}

export function analyzeMediaApi(file) {
  const formData = new FormData()
  formData.append('file', file)
  return requestJson('/api/analyze/media', {
    method: 'POST',
    body: formData,
    timeoutMs: 120000,
  })
}
