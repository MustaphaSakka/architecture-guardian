<script setup lang="ts">
import { computed } from 'vue'

import { analysisSourceLabel } from '@/features/analysis/presentation'
import type { AnalysisSource } from '@/types/api'

const props = defineProps<{
  source: AnalysisSource
}>()

const CLASSES: Record<AnalysisSource, string> = {
  MODEL_OBSERVATION: 'border-info/30 bg-neutral-surface text-info',
  M3_RULE_RESULT: 'border-low/30 bg-low-surface text-low',
  AI_INFERENCE: 'border-warning/30 bg-warning-surface text-warning',
}

const className = computed(
  () => CLASSES[props.source] ?? 'border-border bg-neutral-surface text-neutral',
)
</script>

<template>
  <span
    class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold"
    :class="className"
    :data-source="source"
  >
    {{ analysisSourceLabel(source) }}
  </span>
</template>
