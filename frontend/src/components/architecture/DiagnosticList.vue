<script setup lang="ts">
import { diagnosticSeverityLabel } from '@/features/architecture/presentation'
import type { DiagnosticReport, DiagnosticSeverity } from '@/types/api'

defineProps<{
  diagnostics: DiagnosticReport[]
}>()

const SEVERITY_CLASSES: Record<DiagnosticSeverity, { container: string; label: string }> = {
  INFO: { container: 'border-border bg-surface', label: 'text-info' },
  WARNING: { container: 'border-warning/30 bg-warning-surface', label: 'text-warning' },
  ERROR: { container: 'border-danger/30 bg-danger-surface', label: 'text-danger' },
}
</script>

<template>
  <p v-if="diagnostics.length === 0" class="text-sm text-muted">Aucun diagnostic de mapping.</p>

  <ul v-else class="space-y-2">
    <li
      v-for="(diagnostic, index) in diagnostics"
      :key="`${diagnostic.code}-${index}`"
      class="rounded-md border p-3"
      :class="SEVERITY_CLASSES[diagnostic.severity].container"
      :data-severity="diagnostic.severity"
    >
      <div class="flex flex-wrap items-center gap-2">
        <span class="text-xs font-semibold" :class="SEVERITY_CLASSES[diagnostic.severity].label">
          {{ diagnosticSeverityLabel(diagnostic.severity) }}
        </span>
        <span class="font-mono text-xs text-muted">{{ diagnostic.code }}</span>
      </div>
      <p class="mt-1 text-sm text-ink">{{ diagnostic.message }}</p>
      <p class="mt-1 break-all font-mono text-xs text-muted">{{ diagnostic.path }}</p>
    </li>
  </ul>
</template>
