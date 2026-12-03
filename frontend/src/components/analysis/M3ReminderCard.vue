<script setup lang="ts">
import { useId } from 'vue'
import { RouterLink } from 'vue-router'

import StatusBadge from '@/components/common/StatusBadge.vue'
import type { DeterministicValidationReport } from '@/types/api'

defineProps<{
  evaluation: DeterministicValidationReport | null
}>()

const headingId = `m3-reminder-${useId()}`
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h2 :id="headingId" class="text-base font-semibold text-ink">
        Rappel M3 — autorité de conformité
      </h2>
      <RouterLink to="/evaluation" class="text-sm font-semibold text-primary hover:underline">
        Voir l'évaluation M3
      </RouterLink>
    </div>

    <template v-if="evaluation">
      <dl class="mt-3 grid gap-2 text-sm sm:grid-cols-2">
        <div class="flex items-center gap-2">
          <dt class="text-muted">Statut global</dt>
          <dd><StatusBadge :status="evaluation.global_status" /></dd>
        </div>
        <div class="flex items-center gap-2">
          <dt class="text-muted">Quality Gate</dt>
          <dd><StatusBadge :status="evaluation.quality_gate.status" /></dd>
        </div>
      </dl>
      <p class="mt-2 text-sm text-muted">
        L'analyse M4 ne modifie jamais ce résultat déterministe.
      </p>
    </template>

    <p v-else class="mt-2 text-sm text-muted">
      Aucune évaluation M3 n'est encore disponible dans la session. L'analyse exécute M3 puis M4
      dans le même appel ; le résultat M3 renvoyé sera conservé.
    </p>
  </section>
</template>
