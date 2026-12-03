<script setup lang="ts">
import { computed, useId } from 'vue'
import { RouterLink } from 'vue-router'

import EmptyState from '@/components/common/EmptyState.vue'
import GateBanner from '@/components/common/GateBanner.vue'
import MetricCard from '@/components/common/MetricCard.vue'
import SeverityBadge from '@/components/common/SeverityBadge.vue'
import StatusBadge from '@/components/common/StatusBadge.vue'
import type { DeterministicValidationReport, Severity } from '@/types/api'

const props = defineProps<{
  evaluation: DeterministicValidationReport | null
}>()

const headingId = useId()

const SEVERITY_ORDER: Severity[] = ['INFO', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL']

const hasErrors = computed(() => (props.evaluation?.summary.errors ?? 0) > 0)

function violations(severity: Severity): number {
  return props.evaluation?.summary.violations_by_severity[severity] ?? 0
}
</script>

<template>
  <EmptyState
    v-if="!evaluation"
    title="Aucune évaluation M3"
    description="Lancez les règles déterministes depuis la page Évaluation M3."
  >
    <template #action>
      <RouterLink
        to="/evaluation"
        class="inline-flex rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong"
      >
        Aller à l'évaluation M3
      </RouterLink>
    </template>
  </EmptyState>

  <section
    v-else
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h2 :id="headingId" class="text-base font-semibold text-ink">Dernière évaluation M3</h2>
      <div class="flex items-center gap-2">
        <span class="text-xs text-muted">Statut global</span>
        <StatusBadge :status="evaluation.global_status" />
      </div>
    </div>

    <GateBanner class="mt-4" :gate="evaluation.quality_gate" :heading-level="3" />

    <dl class="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3">
      <MetricCard label="Règles évaluées" :value="evaluation.summary.rules_evaluated" />
      <MetricCard label="PASS" :value="evaluation.summary.passed" />
      <MetricCard label="FAIL" :value="evaluation.summary.failed" />
      <MetricCard label="INCONCLUSIVE" :value="evaluation.summary.inconclusive" />
      <MetricCard label="NOT_APPLICABLE" :value="evaluation.summary.not_applicable" />
      <MetricCard v-if="hasErrors" label="ERROR" :value="evaluation.summary.errors" />
    </dl>

    <div class="mt-5">
      <h3 class="text-sm font-semibold text-ink">Violations par sévérité</h3>
      <ul class="mt-2 flex flex-wrap gap-2">
        <li
          v-for="severity in SEVERITY_ORDER"
          :key="severity"
          class="flex items-center gap-2 rounded-md border border-border px-2.5 py-1"
        >
          <SeverityBadge :severity="severity" />
          <span class="text-sm font-semibold tabular-nums text-ink">{{
            violations(severity)
          }}</span>
        </li>
      </ul>
    </div>

    <RouterLink
      to="/evaluation"
      class="mt-4 inline-flex text-sm font-semibold text-primary hover:underline"
    >
      Voir le détail de l'évaluation M3
    </RouterLink>
  </section>
</template>
