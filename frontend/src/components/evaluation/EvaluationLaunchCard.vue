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
  evaluate: []
}>()

const headingId = `evaluation-launch-${useId()}`
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
    :aria-busy="loading"
  >
    <h2 :id="headingId" class="text-base font-semibold text-ink">Évaluer l'architecture chargée</h2>
    <p class="mt-1 text-sm text-muted">
      {{ workspaceName }}
      <span class="ml-1 break-all font-mono text-xs">{{ workspacePath }}</span>
    </p>
    <p class="mt-1 text-xs text-muted">
      L'évaluation est déterministe et n'effectue aucun appel IA.
    </p>

    <div class="mt-3 flex flex-wrap items-center gap-3">
      <button
        type="button"
        class="inline-flex rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="loading"
        @click="$emit('evaluate')"
      >
        {{ loading ? 'Évaluation en cours…' : "Lancer l'évaluation M3" }}
      </button>
      <p class="text-xs text-muted">Aucune évaluation n'est lancée automatiquement.</p>
    </div>

    <LoadingState v-if="loading" class="mt-3" label="Évaluation M3 en cours…" />

    <ProblemAlert
      v-if="problem"
      class="mt-3"
      :title="problem.title"
      :detail="problem.detail"
      :code="problem.code"
    />
  </section>
</template>
