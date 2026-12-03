import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import ReportExportCard from '@/components/reporting/ReportExportCard.vue'
import { triggerReportDownload } from '@/services/reporting/download'

import { jsonResponse, textResponse } from '../../../helpers/fetch'

vi.mock('@/services/reporting/download', () => ({
  triggerReportDownload: vi.fn(),
}))

const downloadMock = vi.mocked(triggerReportDownload)

function mountCard(
  overrides: Partial<{
    kind: 'load' | 'evaluate' | 'analyze'
    analysisEnableAi: boolean | null
    analysisModeKnown: boolean
  }> = {},
) {
  return mount(ReportExportCard, {
    props: {
      kind: 'evaluate',
      workspacePath: 'workspace.dsl',
      analysisEnableAi: null,
      analysisModeKnown: true,
      ...overrides,
    },
  })
}

function buttonByText(wrapper: Awaited<ReturnType<typeof mountCard>>, text: string) {
  return wrapper.findAll('button').find((button) => button.text().includes(text))
}

beforeEach(() => {
  vi.stubEnv('VITE_API_BASE_URL', '')
  vi.stubGlobal('fetch', vi.fn())
  downloadMock.mockReset()
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
})

describe('ReportExportCard', () => {
  it('does not generate a report automatically', () => {
    mountCard()

    expect(fetch).not.toHaveBeenCalled()
  })

  it('fetches a JSON report, previews it and downloads the fetched file', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(textResponse('{"schema_version":"1.1"}', 200, 'application/json'))
    vi.stubGlobal('fetch', fetchMock)
    const wrapper = mountCard()

    await buttonByText(wrapper, 'Récupérer le rapport')?.trigger('click')
    await flushPromises()

    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/v1/architectures/evaluate?format=json')
    const init = fetchMock.mock.calls[0]?.[1] as RequestInit
    expect(JSON.parse(String(init.body))).toEqual({ workspace_path: 'workspace.dsl' })
    expect(wrapper.get('[role="region"]').text()).toContain('{"schema_version":"1.1"}')
    expect(wrapper.text()).toContain('architecture-guardian-evaluate-workspace.json')
    expect(wrapper.text()).toContain('application/json')

    await buttonByText(wrapper, 'Télécharger le fichier')?.trigger('click')

    expect(downloadMock).toHaveBeenCalledWith(
      expect.objectContaining({
        filename: 'architecture-guardian-evaluate-workspace.json',
        mimeType: 'application/json',
      }),
    )
  })

  it('fetches backend-rendered Markdown and uses the server filename', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        textResponse(
          '# Rapport',
          200,
          'text/markdown; charset=utf-8',
          'attachment; filename="custom.md"',
        ),
      )
    vi.stubGlobal('fetch', fetchMock)
    const wrapper = mountCard()

    await wrapper.get('select').setValue('markdown')
    await buttonByText(wrapper, 'Récupérer le rapport')?.trigger('click')
    await flushPromises()

    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/v1/architectures/evaluate?format=markdown')
    expect(wrapper.get('[role="region"]').text()).toContain('# Rapport')
    expect(wrapper.text()).toContain('custom.md')
    expect(wrapper.text()).toContain('text/markdown')
  })

  it('uses the stored AI mode for an analyze export', async () => {
    const fetchMock = vi.fn().mockResolvedValue(textResponse('{}', 200, 'application/json'))
    vi.stubGlobal('fetch', fetchMock)
    const wrapper = mountCard({
      kind: 'analyze',
      analysisEnableAi: false,
      analysisModeKnown: true,
    })

    expect(wrapper.text()).toContain('Rapport M3 + M4')
    expect(wrapper.text()).toContain('sans IA')
    expect(wrapper.text()).toContain('relance M3 puis M4')

    await buttonByText(wrapper, 'Récupérer le rapport')?.trigger('click')
    await flushPromises()

    const init = fetchMock.mock.calls[0]?.[1] as RequestInit
    expect(JSON.parse(String(init.body))).toEqual({
      workspace_path: 'workspace.dsl',
      enable_ai: false,
    })
  })

  it('explains an unknown AI mode and exports without AI', async () => {
    const fetchMock = vi.fn().mockResolvedValue(textResponse('{}', 200, 'application/json'))
    vi.stubGlobal('fetch', fetchMock)
    const wrapper = mountCard({
      kind: 'analyze',
      analysisEnableAi: null,
      analysisModeKnown: false,
    })

    expect(wrapper.text()).toContain("n'est pas connu")
    await buttonByText(wrapper, 'Récupérer le rapport')?.trigger('click')
    await flushPromises()

    const init = fetchMock.mock.calls[0]?.[1] as RequestInit
    expect(JSON.parse(String(init.body))).toMatchObject({ enable_ai: false })
  })

  it('maps generation errors and never shows a fake preview', async () => {
    const problem = {
      type: 'https://architecture-guardian/errors/rule-catalog-invalid',
      title: 'Internal Server Error',
      status: 500,
      detail: 'An internal error occurred while loading the rule catalog.',
      instance: '/api/v1/architectures/evaluate',
      code: 'RULE_CATALOG_INVALID',
      errors: null,
    }
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse(problem, 500, 'application/problem+json')),
    )
    const wrapper = mountCard()

    await buttonByText(wrapper, 'Récupérer le rapport')?.trigger('click')
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toContain('Catalogue de règles invalide')
    expect(wrapper.find('[role="region"]').exists()).toBe(false)
  })

  it('rejects a wrong MIME type instead of treating JSON as Markdown', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(textResponse('{"detail":"erreur"}', 200, 'application/json')),
    )
    const wrapper = mountCard()

    await wrapper.get('select').setValue('markdown')
    await buttonByText(wrapper, 'Récupérer le rapport')?.trigger('click')
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toContain('Réponse inattendue')
    expect(wrapper.text()).toContain("Le backend n'a pas renvoyé le format de rapport demandé.")
  })

  it('announces loading and disables the action', async () => {
    let resolveFetch: (response: Response) => void = () => undefined
    vi.stubGlobal(
      'fetch',
      vi.fn().mockReturnValue(
        new Promise<Response>((resolve) => {
          resolveFetch = resolve
        }),
      ),
    )
    const wrapper = mountCard()
    const button = buttonByText(wrapper, 'Récupérer le rapport')

    await button?.trigger('click')

    expect(button?.attributes('disabled')).toBeDefined()
    expect(wrapper.get('[role="status"]').text()).toContain('Génération du rapport en cours')

    resolveFetch(textResponse('{}', 200, 'application/json'))
    await flushPromises()

    expect(wrapper.find('[role="region"]').exists()).toBe(true)
  })

  it('clears the preview when the format changes', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(textResponse('{}', 200, 'application/json')))
    const wrapper = mountCard()

    await buttonByText(wrapper, 'Récupérer le rapport')?.trigger('click')
    await flushPromises()
    expect(wrapper.find('[role="region"]').exists()).toBe(true)

    await wrapper.get('select').setValue('markdown')

    expect(wrapper.find('[role="region"]').exists()).toBe(false)
  })
})
