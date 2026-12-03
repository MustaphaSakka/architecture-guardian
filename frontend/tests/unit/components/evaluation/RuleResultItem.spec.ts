import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import RuleResultItem from '@/components/evaluation/RuleResultItem.vue'

import { makeReport, makeRuleResult } from '../../../fixtures/reports'
import { createTestRouter } from '../../../helpers/router'

const ELEMENTS_BY_ID = new Map(
  makeReport('load').architecture.elements.map((element) => [element.id, element]),
)

async function mountItem(result = makeRuleResult(), blocking = true) {
  const router = await createTestRouter()
  return mount(RuleResultItem, {
    props: { result, blocking, elementsById: ELEMENTS_BY_ID },
    global: { plugins: [router] },
  })
}

describe('RuleResultItem', () => {
  it('shows status, severity and the blocking marker in the summary', async () => {
    const wrapper = await mountItem()

    const summary = wrapper.get('summary').text()

    expect(summary).toContain('SEC-001')
    expect(summary).toContain('Authentification déclarée')
    expect(summary).toContain('FAIL — Non conforme')
    expect(summary).toContain('HIGH — Élevée')
    expect(summary).toContain('Bloquante')
  })

  it('shows the detailed rule information and findings', async () => {
    const wrapper = await mountItem()

    const text = wrapper.text()

    expect(text).toContain(
      "Toute API exposée doit déclarer un mécanisme d'authentification accepté.",
    )
    expect(text).toContain("L'API expose un endpoint sans authentification déclarée.")
    expect(text).toContain('Déclarer un mécanisme OIDC, OAuth2 ou JWT')
    expect(text).toContain('1.0.0')
    expect(text).toContain('Éléments concernés')
    expect(text).toContain('API')
    expect(text).toContain('Constats détaillés')
    expect(text).toContain('Élément')
    expect(text).toContain("L'élément API ne déclare aucune authentification.")
    expect(text).toContain('api_tags')
    expect(text).toContain('security.authentication')
  })

  it('links referenced elements to the architecture explorer', async () => {
    const wrapper = await mountItem()

    const links = wrapper.findAll('a')

    expect(links.length).toBeGreaterThan(0)
    expect(links.every((link) => link.attributes('href') === '/architecture?element=3')).toBe(true)
  })

  it('does not invent a link for an unknown element', async () => {
    const wrapper = await mountItem(
      makeRuleResult({
        element_ids: ['ghost'],
        findings: [
          {
            subject: 'ELEMENT',
            subject_id: 'ghost',
            message: 'Élément inconnu.',
            context: {},
          },
        ],
      }),
      false,
    )

    expect(wrapper.text()).toContain('ghost (élément non chargé)')
    expect(wrapper.findAll('a')).toHaveLength(0)
  })

  it('keeps non-PASS statuses distinct from blocking violations', async () => {
    const wrapper = await mountItem(
      makeRuleResult({
        status: 'INCONCLUSIVE',
        severity: 'MEDIUM',
        element_ids: [],
        findings: [],
      }),
      false,
    )

    expect(wrapper.get('summary').text()).toContain('INCONCLUSIVE — Indéterminé')
    expect(wrapper.get('summary').text()).not.toContain('Bloquante')
  })
})
