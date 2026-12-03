import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ProblemAlert from '@/components/common/ProblemAlert.vue'

describe('ProblemAlert', () => {
  it('exposes an alert with the problem detail and stable code', () => {
    const wrapper = mount(ProblemAlert, {
      props: {
        title: 'Workspace introuvable',
        detail: 'Workspace file was not found.',
        code: 'WORKSPACE_NOT_FOUND',
      },
    })

    expect(wrapper.get('[role="alert"]').text()).toContain('Workspace introuvable')
    expect(wrapper.text()).toContain('Workspace file was not found.')
    expect(wrapper.text()).toContain('WORKSPACE_NOT_FOUND')
  })
})
