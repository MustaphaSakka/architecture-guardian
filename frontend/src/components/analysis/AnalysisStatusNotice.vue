<script setup lang="ts">
import { computed, useId } from 'vue'

import StatusBadge from '@/components/common/StatusBadge.vue'
import { analysisErrorAdvice } from '@/features/analysis/presentation'
import type { AiAnalysisReport } from '@/types/api'

const props = defineProps<{
  analysis: AiAnalysisReport
  requestedAi: boolean | null
}>()

const headingId = `analysis-status-${useId()}`
const warningsHeadingId = `analysis-status-warnings-${useId()}`

const advice = computed(() => analysisErrorAdvice(props.analysis.error_code, props.requestedAi))
const canRetry = computed(() => props.analysis.status === 'FAILED')
const containerClass = computed(() =>
  props.analysis.status === 'FAILED'
    ? 'border-danger/40 bg-danger-surface/40'
    : 'border-warning/40 bg-warning-surface/40',
)
</script>

<template>
  <section
    class="rounded-md border p-4 sm:p-5"
    :class="containerClass"
    :aria-labelledby="headingId"
  >
    <div class="flex flex-wrap items-center gap-2">
      <h2 :id="headingId" class="text-base font-semibold text-ink">État de l'analyse M4</h2>
      <StatusBadge :status="analysis.status" />
    </div>

    <div v-if="advice" class="mt-2">
      <p class="text-sm font-semibold text-ink">{{ advice.title }}</p>
      <p class="mt-1 text-sm text-ink">{{ advice.advice }}</p>
    </div>

    <p class="mt-2 text-sm text-ink">{{ analysis.error_message ?? analysis.summary }}</p>
    <p v-if="analysis.error_code" class="mt-1 font-mono text-xs text-muted">
      Code : {{ analysis.error_code }}
    </p>

    <div v-if="analysis.context_warnings.length || analysis.grounding_warnings.length" class="mt-3">
      <h3 :id="warningsHeadingId" class="text-sm font-semibold text-ink">Avertissements</h3>
      <ul class="mt-1 space-y-1 text-sm text-warning">
        <li v-for="(warning, index) in analysis.context_warnings" :key="index">
          {{ warning }}
        </li>
        <li
          v-for="(warning, index) in analysis.grounding_warnings"
          :key="`${warning.code}-${warning.reference ?? 'none'}-${index}`"
        >
          <span class="font-semibold">{{ warning.code }}</span> — {{ warning.message }}
          <span v-if="warning.reference" class="font-mono text-xs">
            ({{ warning.reference }})
          </span>
        </li>
      </ul>
    </div>

    <p class="mt-3 text-sm font-semibold text-ink">
      L'évaluation M3 reste disponible et inchangée.
    </p>
    <p v-if="canRetry" class="mt-1 text-sm text-muted">
      Vous pouvez relancer l'analyse avec le bouton ci-dessus.
    </p>
  </section>
</template>
