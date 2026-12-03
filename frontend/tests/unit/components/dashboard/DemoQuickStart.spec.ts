import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import DemoQuickStart from '@/components/dashboard/DemoQuickStart.vue'

import { createTestRouter } from '../../../helpers/router'

describe('DemoQuickStart', () => {
  it('links to the real nominal example workspaces', async () => {
    const router = await createTestRouter()
    const wrapper = mount(DemoQuickStart, { global: { plugins: [router] } })

    const hrefs = wrapper
      .findAll('a')
      .map((link) => decodeURIComponent(link.attributes('href') ?? ''))

    expect(hrefs).toContain('/architecture?workspace=workspace.dsl')
    expect(hrefs).toContain('/architecture?workspace=examples/interventions-compliant.dsl')
    expect(hrefs).toContain('/architecture?workspace=examples/interventions-non-compliant.dsl')
    expect(hrefs).toContain('/architecture?workspace=examples/interventions-incomplete.dsl')
    expect(hrefs).toContain('/architecture?workspace=examples/interventions-minimal.dsl')
  })

  it('keeps the invalid DSL example separate from the nominal journey', async () => {
    const router = await createTestRouter()
    const wrapper = mount(DemoQuickStart, { global: { plugins: [router] } })

    const nominalLinks = wrapper.findAll('ul a')
    const invalidLinks = wrapper.findAll('details a')

    expect(nominalLinks.some((link) => link.html().includes('invalid.dsl'))).toBe(false)
    expect(invalidLinks).toHaveLength(1)
    expect(decodeURIComponent(invalidLinks[0]?.attributes('href') ?? '')).toContain(
      'examples/invalid.dsl',
    )
  })

  it('never references files outside the allowed workspace root', async () => {
    const router = await createTestRouter()
    const wrapper = mount(DemoQuickStart, { global: { plugins: [router] } })

    const hrefs = wrapper
      .findAll('a')
      .map((link) => decodeURIComponent(link.attributes('href') ?? ''))

    expect(hrefs.some((href) => href.includes('workspace=intervention.dsl'))).toBe(false)
    expect(hrefs.some((href) => href.includes('tools/tmp'))).toBe(false)
  })
})
