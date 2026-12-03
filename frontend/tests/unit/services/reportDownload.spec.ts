import { afterEach, describe, expect, it, vi } from 'vitest'

import { triggerReportDownload } from '@/services/reporting/download'

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

describe('triggerReportDownload', () => {
  it('creates a blob, clicks a download anchor and revokes the URL', () => {
    const createObjectURL = vi.fn(() => 'blob:report')
    const revokeObjectURL = vi.fn()
    vi.stubGlobal('URL', { ...globalThis.URL, createObjectURL, revokeObjectURL })
    let downloadedName = ''
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (
      this: HTMLAnchorElement,
    ) {
      downloadedName = this.download
    })

    triggerReportDownload({
      text: '{"schema_version":"1.1"}',
      filename: 'report.json',
      mimeType: 'application/json',
      format: 'json',
      kind: 'evaluate',
    })

    expect(createObjectURL).toHaveBeenCalledWith(expect.any(Blob))
    expect(downloadedName).toBe('report.json')
    expect(click).toHaveBeenCalledTimes(1)
    expect(revokeObjectURL).toHaveBeenCalledWith('blob:report')
  })
})
