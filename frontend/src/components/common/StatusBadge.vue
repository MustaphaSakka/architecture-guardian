<script setup lang="ts">
import { computed } from 'vue'

interface StatusMeta {
  label: string
  className: string
}

const STATUS_META: Record<string, StatusMeta> = {
  PASS: {
    label: 'PASS — Conforme',
    className: 'border-success/30 bg-success-surface text-success',
  },
  FAIL: {
    label: 'FAIL — Non conforme',
    className: 'border-danger/30 bg-danger-surface text-danger',
  },
  INCONCLUSIVE: {
    label: 'INCONCLUSIVE — Indéterminé',
    className: 'border-warning/30 bg-warning-surface text-warning',
  },
  NOT_APPLICABLE: {
    label: 'NOT_APPLICABLE — Non applicable',
    className: 'border-neutral/30 bg-neutral-surface text-neutral',
  },
  ERROR: {
    label: 'ERROR — Erreur',
    className: 'border-critical/30 bg-danger-surface text-critical',
  },
  COMPLETED: {
    label: 'COMPLETED — Terminée',
    className: 'border-success/30 bg-success-surface text-success',
  },
  SKIPPED: {
    label: 'SKIPPED — Ignorée',
    className: 'border-neutral/30 bg-neutral-surface text-neutral',
  },
  FAILED: {
    label: 'FAILED — Échouée',
    className: 'border-danger/30 bg-danger-surface text-danger',
  },
  REFUSED: {
    label: 'REFUSED — Refusée',
    className: 'border-warning/30 bg-warning-surface text-warning',
  },
}

const fallback: StatusMeta = {
  label: 'Statut inconnu',
  className: 'border-border bg-neutral-surface text-neutral',
}

const props = defineProps<{
  status: string
}>()

const meta = computed<StatusMeta>(() => STATUS_META[props.status] ?? fallback)
</script>

<template>
  <span
    class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold"
    :class="meta.className"
    :data-status="status"
  >
    {{ meta.label }}
  </span>
</template>
