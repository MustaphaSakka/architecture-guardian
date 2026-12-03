import { ref, type Ref } from 'vue'

import { describeLoadError, type LoadProblem } from '@/features/architecture/errors'
import { loadArchitecture } from '@/services/api/architectures'
import { useSessionStore } from '@/stores/session'

export interface WorkspaceLoader {
  loading: Ref<boolean>
  problem: Ref<LoadProblem | null>
  load: (workspacePath: string) => Promise<boolean>
  cancel: () => void
}

/**
 * Load one workspace and update the session store only on success.
 *
 * A failed attempt leaves the previously loaded architecture intact. A
 * successful attempt uses the store method that invalidates M3/M4 results.
 */
export function useWorkspaceLoader(): WorkspaceLoader {
  const session = useSessionStore()
  const loading = ref(false)
  const problem = ref<LoadProblem | null>(null)
  let controller: AbortController | null = null

  async function load(workspacePath: string): Promise<boolean> {
    const path = workspacePath.trim()

    if (loading.value) {
      return false
    }
    if (!path) {
      problem.value = {
        title: 'Chemin requis',
        detail: 'Saisissez un chemin relatif vers un fichier .dsl.',
        code: null,
      }
      return false
    }

    loading.value = true
    problem.value = null
    controller = new AbortController()

    try {
      const report = await loadArchitecture(path, { signal: controller.signal })
      session.setArchitecture(path, report)
      return true
    } catch (caught) {
      if (caught instanceof DOMException && caught.name === 'AbortError') {
        return false
      }
      problem.value = describeLoadError(caught)
      return false
    } finally {
      loading.value = false
      controller = null
    }
  }

  function cancel(): void {
    controller?.abort()
  }

  return { loading, problem, load, cancel }
}
