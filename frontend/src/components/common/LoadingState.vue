<script setup lang="ts">
withDefaults(
  defineProps<{
    label?: string
  }>(),
  { label: 'Chargement en cours…' },
)
</script>

<template>
  <div role="status" aria-live="polite" class="flex items-center gap-3 text-sm text-muted">
    <span
      class="h-4 w-4 animate-spin rounded-full border-2 border-border border-t-primary"
      aria-hidden="true"
    />
    <span>{{ label }}</span>
  </div>
</template>
