<script setup lang="ts">
import { computed, useId } from 'vue'

import GateBanner from '@/components/common/GateBanner.vue'
import MetricCard from '@/components/common/MetricCard.vue'
import SeverityBadge from '@/components/common/SeverityBadge.vue'
import StatusBadge from '@/components/common/StatusBadge.vue'
import { severityViolationEntries } from '@/features/evaluation/filters'
import type { DeterministicValidationReport } from '@/types/api'

const props = defineProps<{
  evaluation: DeterministicValidationReport
  blockingViolationCount: number
}>()

const summaryHeadingId = `evaluation-summary-${useId()}`

const severityEntries = computed(() =>
  severityViolationEntries(props.evaluation.summary.violations_by_severity),
)
const blockingRuleCount = computed(() => props.evaluation.quality_gate.blocking_rule_ids.length)
</script>

<template>
  <div class="space-y-4">
    <GateBanner :gate="evaluation.quality_gate" />

    <p class="text-sm text-muted">
      {{ blockingRuleCount }} règle{{ blockingRuleCount > 1 ? 's' : '' }} bloquante{{
        blockingRuleCount > 1 ? 's' : ''
      }}
      · {{ blockingViolationCount }} résultat{{ blockingViolationCount > 1 ? 's' : '' }} bloquant{{
        blockingViolationCount > 1 ? 's' : ''
      }}
    </p>

    <section
      class="rounded-md border border-border bg-surface p-4 sm:p-5"
      :aria-labelledby="summaryHeadingId"
    >
      <div class="flex flex-wrap items-center gap-2">
        <h2 :id="summaryHeadingId" class="text-base font-semibold text-ink">Synthèse M3</h2>
        <span class="text-xs text-muted">Statut global</span>
        <StatusBadge :status="evaluation.global_status" />
      </div>
      <p class="mt-1 text-sm text-muted">
        Le statut global et la Quality Gate sont deux indicateurs distincts.
      </p>

      <dl class="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3">
        <MetricCard label="Règles évaluées" :value="evaluation.summary.rules_evaluated" />
        <MetricCard label="PASS" :value="evaluation.summary.passed" />
        <MetricCard label="FAIL" :value="evaluation.summary.failed" />
        <MetricCard label="INCONCLUSIVE" :value="evaluation.summary.inconclusive" />
        <MetricCard label="NOT_APPLICABLE" :value="evaluation.summary.not_applicable" />
        <MetricCard label="ERROR" :value="evaluation.summary.errors" />
      </dl>

      <div class="mt-4">
        <h3 class="text-sm font-semibold text-ink">Violations par sévérité</h3>
        <ul v-if="severityEntries.length" class="mt-2 flex flex-wrap gap-2">
          <li
            v-for="entry in severityEntries"
            :key="entry.severity"
            class="flex items-center gap-2 rounded-md border border-border px-2.5 py-1"
          >
            <SeverityBadge :severity="entry.severity" />
            <span class="text-sm font-semibold tabular-nums text-ink">{{ entry.count }}</span>
          </li>
        </ul>
        <p v-else class="mt-1 text-sm text-muted">Aucune violation par sévérité.</p>
      </div>
    </section>
  </div>
</template>
