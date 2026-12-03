import { ref, type Ref } from 'vue'

import { describeLoadError, type ApiProblem } from '@/features/architecture/errors'
import { evaluateArchitecture } from '@/services/api/architectures'
import { useSessionStore } from '@/stores/session'

export interface EvaluationRunner {
  loading: Ref<boolean>
  problem: Ref<ApiProblem | null>
  run: () => Promise<boolean>
  cancel: () => void
}

/**
 * Run M3 for the workspace already loaded in the session.
 *
 * The previous evaluation is only replaced after a successful call. This
 * composable never calls the M4 analysis endpoint.
 */
export function useEvaluationRunner(): EvaluationRunner {
  const session = useSessionStore()
  const loading = ref(false)
  const problem = ref<ApiProblem | null>(null)
  let controller: AbortController | null = null

  async function run(): Promise<boolean> {
    if (loading.value) {
      return false
    }

    const workspacePath = session.workspacePath
    if (workspacePath === null) {
      problem.value = {
        title: 'Aucune architecture chargée',
        detail: 'Chargez un workspace Structurizr DSL avant de lancer une évaluation M3.',
        code: null,
      }
      return false
    }

    loading.value = true
    problem.value = null
    controller = new AbortController()

    try {
      const report = await evaluateArchitecture(workspacePath, { signal: controller.signal })
      session.setEvaluation(report)
      return true
    } catch (caught) {
      if (caught instanceof DOMException && caught.name === 'AbortError') {
        return false
      }
      problem.value = describeLoadError(caught, "L'évaluation a échoué")
      return false
    } finally {
      loading.value = false
      controller = null
    }
  }

  function cancel(): void {
    controller?.abort()
  }

  return { loading, problem, run, cancel }
}
