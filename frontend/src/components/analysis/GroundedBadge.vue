<script setup lang="ts">
import { computed } from 'vue'

import { groundedLabel } from '@/features/analysis/presentation'

const props = defineProps<{
  grounded: boolean
}>()

const className = computed(() =>
  props.grounded
    ? 'border-success/30 bg-success-surface text-success'
    : 'border-warning/30 bg-warning-surface text-warning',
)
</script>

<template>
  <span
    class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold"
    :class="className"
    :data-grounded="grounded"
  >
    {{ groundedLabel(grounded) }}
  </span>
</template>
