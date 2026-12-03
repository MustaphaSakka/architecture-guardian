<script setup lang="ts">
import { computed, useId } from 'vue'

import StatusBadge from '@/components/common/StatusBadge.vue'
import { assessmentLabel } from '@/features/analysis/presentation'
import type { AiAnalysisReport } from '@/types/api'

const props = defineProps<{
  analysis: AiAnalysisReport
}>()

const headingId = `analysis-summary-${useId()}`
const metadataHeadingId = `analysis-metadata-${useId()}`
const warningsHeadingId = `analysis-warnings-${useId()}`

const assessment = computed(() => assessmentLabel(props.analysis.overall_assessment))
const metadata = computed(() => props.analysis.metadata)

function optional(value: string | number | null): string {
  return value === null ? 'Non disponible' : String(value)
}

function booleanLabel(value: boolean): string {
  return value ? 'Oui' : 'Non'
}
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <div class="flex flex-wrap items-center gap-2">
      <h2 :id="headingId" class="text-base font-semibold text-ink">Synthèse de l'analyse M4</h2>
      <StatusBadge :status="analysis.status" />
    </div>

    <p class="mt-2 text-sm text-muted">
      Évaluation globale :
      <span class="font-semibold text-ink">{{ assessment }}</span>
    </p>
    <p class="mt-2 text-sm text-ink">{{ analysis.summary }}</p>

    <div class="mt-4">
      <h3 :id="metadataHeadingId" class="text-sm font-semibold text-ink">Métadonnées</h3>
      <dl class="mt-2 grid gap-2 text-sm sm:grid-cols-2">
        <div class="flex justify-between gap-2">
          <dt class="text-muted">Provider</dt>
          <dd class="text-ink">{{ metadata.provider }}</dd>
        </div>
        <div class="flex justify-between gap-2">
          <dt class="text-muted">Modèle</dt>
          <dd class="text-ink">{{ metadata.model }}</dd>
        </div>
        <div class="flex justify-between gap-2">
          <dt class="text-muted">Durée</dt>
          <dd class="text-ink">{{ metadata.duration_ms }} ms</dd>
        </div>
        <div class="flex justify-between gap-2">
          <dt class="text-muted">Tokens entrée / sortie</dt>
          <dd class="text-ink">
            {{ optional(metadata.input_tokens) }} / {{ optional(metadata.output_tokens) }}
          </dd>
        </div>
        <div class="flex justify-between gap-2">
          <dt class="text-muted">Contexte (caractères)</dt>
          <dd class="text-ink">{{ metadata.context_characters }}</dd>
        </div>
        <div class="flex justify-between gap-2">
          <dt class="text-muted">Contexte tronqué</dt>
          <dd class="text-ink">{{ booleanLabel(metadata.context_truncated) }}</dd>
        </div>
        <div class="flex justify-between gap-2">
          <dt class="text-muted">Éléments omis</dt>
          <dd class="text-ink">{{ metadata.omitted_elements }}</dd>
        </div>
        <div class="flex justify-between gap-2">
          <dt class="text-muted">Relations omises</dt>
          <dd class="text-ink">{{ metadata.omitted_relationships }}</dd>
        </div>
        <div class="flex justify-between gap-2">
          <dt class="text-muted">Règles omises</dt>
          <dd class="text-ink">{{ metadata.omitted_rules }}</dd>
        </div>
        <div class="flex justify-between gap-2">
          <dt class="text-muted">Fin de génération</dt>
          <dd class="text-ink">{{ optional(metadata.finish_reason) }}</dd>
        </div>
      </dl>
    </div>

    <div v-if="analysis.context_warnings.length || analysis.grounding_warnings.length" class="mt-4">
      <h3 :id="warningsHeadingId" class="text-sm font-semibold text-ink">Avertissements</h3>
      <ul class="mt-2 space-y-1 text-sm text-warning">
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
  </section>
</template>
