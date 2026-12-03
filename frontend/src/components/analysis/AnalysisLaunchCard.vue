<script setup lang="ts">
import { useId } from 'vue'

import LoadingState from '@/components/common/LoadingState.vue'
import ProblemAlert from '@/components/common/ProblemAlert.vue'
import type { ApiProblem } from '@/features/architecture/errors'

defineProps<{
  workspaceName: string
  workspacePath: string
  loading: boolean
  problem: ApiProblem | null
}>()

defineEmits<{
  analyze: [enableAi: boolean]
}>()

const headingId = `analysis-launch-${useId()}`
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
    :aria-busy="loading"
  >
    <h2 :id="headingId" class="text-base font-semibold text-ink">Lancer une analyse qualitative</h2>
    <p class="mt-1 text-sm text-muted">
      {{ workspaceName }}
      <span class="ml-1 break-all font-mono text-xs">{{ workspacePath }}</span>
    </p>
    <p class="mt-1 text-xs text-muted">
      Le backend exécute M3 puis M4 dans le même appel. L'activation globale de l'IA est contrôlée
      côté backend : demander l'IA ne contourne pas une configuration désactivée.
    </p>

    <div class="mt-3 flex flex-wrap items-center gap-3">
      <button
        type="button"
        class="inline-flex rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="loading"
        @click="$emit('analyze', true)"
      >
        {{ loading ? 'Analyse en cours…' : "Lancer l'analyse IA" }}
      </button>
      <button
        type="button"
        class="inline-flex rounded-md border border-border px-4 py-2 text-sm font-semibold text-ink hover:bg-neutral-surface disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="loading"
        @click="$emit('analyze', false)"
      >
        Lancer sans IA
      </button>
      <p class="text-xs text-muted">Aucune analyse n'est lancée automatiquement.</p>
    </div>

    <LoadingState v-if="loading" class="mt-3" label="Analyse M4 en cours…" />

    <ProblemAlert
      v-if="problem"
      class="mt-3"
      :title="problem.title"
      :detail="problem.detail"
      :code="problem.code"
    />
  </section>
</template>
