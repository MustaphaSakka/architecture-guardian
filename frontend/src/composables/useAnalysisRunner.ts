import { ref, type Ref } from 'vue'

import { describeLoadError, type ApiProblem } from '@/features/architecture/errors'
import { analyzeArchitecture } from '@/services/api/architectures'
import { useSessionStore } from '@/stores/session'

export interface AnalysisRunner {
  loading: Ref<boolean>
  problem: Ref<ApiProblem | null>
  run: (enableAi: boolean) => Promise<boolean>
  cancel: () => void
}

/**
 * Run one /analyze call for the loaded workspace.
 *
 * The backend evaluates M3 first, then optionally runs M4. A successful HTTP
 * response is stored as one report containing both sections; an HTTP failure
 * leaves the previous M3 and M4 reports untouched.
 */
export function useAnalysisRunner(): AnalysisRunner {
  const session = useSessionStore()
  const loading = ref(false)
  const problem = ref<ApiProblem | null>(null)
  let controller: AbortController | null = null

  async function run(enableAi: boolean): Promise<boolean> {
    if (loading.value) {
      return false
    }

    const workspacePath = session.workspacePath
    if (workspacePath === null) {
      problem.value = {
        title: 'Aucune architecture chargée',
        detail: 'Chargez un workspace Structurizr DSL avant de lancer une analyse M4.',
        code: null,
      }
      return false
    }

    loading.value = true
    problem.value = null
    controller = new AbortController()

    try {
      const report = await analyzeArchitecture(workspacePath, enableAi, {
        signal: controller.signal,
      })
      session.setAnalyzedReport(report, enableAi)
      return true
    } catch (caught) {
      if (caught instanceof DOMException && caught.name === 'AbortError') {
        return false
      }
      problem.value = describeLoadError(caught, "L'analyse a échoué")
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
