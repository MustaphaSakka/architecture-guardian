<script setup lang="ts">
defineProps<{
  label: string
  value: string | number
  hint?: string
}>()
</script>

<template>
  <div class="rounded-md border border-border bg-surface p-4">
    <dt class="text-sm text-muted">{{ label }}</dt>
    <dd class="mt-1 text-2xl font-semibold tabular-nums text-ink">{{ value }}</dd>
    <p v-if="hint" class="mt-1 text-xs text-muted">{{ hint }}</p>
  </div>
</template>
