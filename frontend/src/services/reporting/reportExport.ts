import { requestText } from '@/services/api/http'

export type ReportKind = 'load' | 'evaluate' | 'analyze'
export type ReportFormat = 'json' | 'markdown'

export interface ReportExportRequest {
  kind: ReportKind
  workspacePath: string
  format: ReportFormat
  enableAi?: boolean
  signal?: AbortSignal
}

export interface ReportExport {
  text: string
  filename: string
  mimeType: 'application/json' | 'text/markdown'
  format: ReportFormat
  kind: ReportKind
}

/** The backend answered successfully but not with the requested format. */
export class ReportExportError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'ReportExportError'
  }
}

const ENDPOINTS: Record<ReportKind, string> = {
  load: '/api/v1/architectures/load',
  evaluate: '/api/v1/architectures/evaluate',
  analyze: '/api/v1/architectures/analyze',
}

const EXPECTED_MIME: Record<ReportFormat, 'application/json' | 'text/markdown'> = {
  json: 'application/json',
  markdown: 'text/markdown',
}

const ACCEPT: Record<ReportFormat, string> = {
  json: 'application/json',
  markdown: 'text/markdown',
}

const EXTENSIONS: Record<ReportFormat, string> = {
  json: 'json',
  markdown: 'md',
}

const TIMEOUTS_MS: Record<ReportKind, number> = {
  load: 120_000,
  evaluate: 120_000,
  analyze: 330_000,
}

export function reportPath(kind: ReportKind, format: ReportFormat): string {
  return `${ENDPOINTS[kind]}?format=${format}`
}

export function reportRequestBody(
  kind: ReportKind,
  workspacePath: string,
  enableAi = true,
): Record<string, unknown> {
  const body: Record<string, unknown> = { workspace_path: workspacePath }
  if (kind === 'analyze') {
    body['enable_ai'] = enableAi
  }
  return body
}

/** Keep only a safe basename, without path traversal or control characters. */
export function sanitizeFilename(value: string): string {
  const basename = value.split(/[\\/]/).pop() ?? ''
  const normalized = basename
    .replace(/[^a-zA-Z0-9._-]/g, '-')
    .replace(/^\.+/, '')
    .replace(/-+/g, '-')
    .slice(0, 120)
  return normalized === '.' || normalized === '..' ? '' : normalized
}

function basenameWithoutExtension(workspacePath: string): string {
  const basename = workspacePath.split(/[\\/]/).pop() ?? 'workspace'
  return basename.replace(/\.[^.]+$/, '')
}

export function parseContentDispositionFilename(header: string | null): string | null {
  if (header === null || header.trim() === '') {
    return null
  }

  const utf8 = /filename\*=UTF-8''([^;]+)/i.exec(header)
  if (utf8?.[1]) {
    try {
      return decodeURIComponent(utf8[1].trim())
    } catch {
      return utf8[1].trim()
    }
  }

  const quoted = /filename="([^"]+)"/i.exec(header)
  if (quoted?.[1]) {
    return quoted[1]
  }

  const plain = /filename=([^;]+)/i.exec(header)
  return plain?.[1]?.trim() ?? null
}

export function buildReportFilename(
  kind: ReportKind,
  workspacePath: string,
  format: ReportFormat,
  serverFilename: string | null = null,
): string {
  if (serverFilename !== null) {
    const sanitized = sanitizeFilename(serverFilename)
    if (sanitized !== '') {
      return sanitized
    }
  }

  const base = sanitizeFilename(basenameWithoutExtension(workspacePath)) || 'workspace'
  return `architecture-guardian-${kind}-${base}.${EXTENSIONS[format]}`
}

/**
 * Fetch the backend-rendered report in the requested format.
 *
 * The backend does not expose a report store; this explicit call regenerates
 * the report through the same load/evaluate/analyze endpoint.
 */
export async function fetchReportExport(request: ReportExportRequest): Promise<ReportExport> {
  const response = await requestText(
    reportPath(request.kind, request.format),
    {
      method: 'POST',
      body: JSON.stringify(
        reportRequestBody(request.kind, request.workspacePath, request.enableAi ?? true),
      ),
    },
    {
      signal: request.signal,
      timeoutMs: TIMEOUTS_MS[request.kind],
    },
    ACCEPT[request.format],
  )

  const expectedMime = EXPECTED_MIME[request.format]
  if (!response.contentType.toLowerCase().includes(expectedMime)) {
    throw new ReportExportError("Le backend n'a pas renvoyé le format de rapport demandé.")
  }

  return {
    text: response.text,
    filename: buildReportFilename(
      request.kind,
      request.workspacePath,
      request.format,
      parseContentDispositionFilename(response.contentDisposition),
    ),
    mimeType: expectedMime,
    format: request.format,
    kind: request.kind,
  }
}
