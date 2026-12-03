<script setup lang="ts">
import { computed } from 'vue'

interface SeverityMeta {
  label: string
  className: string
}

const SEVERITY_META: Record<string, SeverityMeta> = {
  INFO: {
    label: 'INFO — Information',
    className: 'border-info/30 bg-neutral-surface text-info',
  },
  LOW: {
    label: 'LOW — Faible',
    className: 'border-low/30 bg-low-surface text-low',
  },
  MEDIUM: {
    label: 'MEDIUM — Moyenne',
    className: 'border-medium/30 bg-warning-surface text-medium',
  },
  HIGH: {
    label: 'HIGH — Élevée',
    className: 'border-high/30 bg-high-surface text-high',
  },
  CRITICAL: {
    label: 'CRITICAL — Critique',
    className: 'border-critical/30 bg-danger-surface text-critical',
  },
}

const fallback: SeverityMeta = {
  label: 'Sévérité inconnue',
  className: 'border-border bg-neutral-surface text-neutral',
}

const props = defineProps<{
  severity: string
}>()

const meta = computed<SeverityMeta>(() => SEVERITY_META[props.severity] ?? fallback)
</script>

<template>
  <span
    class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold"
    :class="meta.className"
    :data-severity="severity"
  >
    {{ meta.label }}
  </span>
</template>
