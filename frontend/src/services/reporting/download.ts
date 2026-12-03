import type { ReportExport } from './reportExport'

/** Trigger a browser download from backend-rendered report content. */
export function triggerReportDownload(report: ReportExport): void {
  const blob = new Blob([report.text], { type: report.mimeType })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = report.filename
  anchor.rel = 'noopener'
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  URL.revokeObjectURL(url)
}
