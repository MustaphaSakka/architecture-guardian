<script setup lang="ts">
import { computed, useId } from 'vue'

import { ShieldCheck, TriangleAlert } from '@lucide/vue'

import type { QualityGateReport } from '@/types/api'

const props = withDefaults(
  defineProps<{
    gate: QualityGateReport
    headingLevel?: 2 | 3
  }>(),
  { headingLevel: 2 },
)

const headingId = useId()
const passed = computed(() => props.gate.status === 'PASS')
const blockingRules = computed(() => props.gate.blocking_rule_ids.join(', '))
</script>

<template>
  <section
    class="rounded-md border p-4 sm:p-5"
    :class="
      passed
        ? 'border-success/30 bg-success-surface text-success'
        : 'border-danger/30 bg-danger-surface text-danger'
    "
    :aria-labelledby="headingId"
    :data-gate-status="gate.status"
  >
    <div class="flex items-start gap-3">
      <ShieldCheck v-if="passed" class="mt-0.5 h-6 w-6 shrink-0" aria-hidden="true" />
      <TriangleAlert v-else class="mt-0.5 h-6 w-6 shrink-0" aria-hidden="true" />
      <div class="min-w-0">
        <component
          :is="`h${headingLevel}`"
          :id="headingId"
          class="text-base font-semibold sm:text-lg"
        >
          Quality Gate : {{ gate.status }}
        </component>
        <p class="mt-1 text-sm">
          {{ passed ? 'Aucune règle bloquante en échec.' : 'Des règles bloquantes sont en échec.' }}
        </p>
        <p class="mt-1 text-sm">{{ gate.reason }}</p>
        <p v-if="blockingRules" class="mt-2 text-sm">
          <span class="font-semibold">Règles bloquantes :</span> {{ blockingRules }}
        </p>
      </div>
    </div>
  </section>
</template>
