<script setup lang="ts">
import { CircleCheck, CircleX, RefreshCw } from '@lucide/vue'
import { computed, onMounted } from 'vue'

import { useBackendHealth } from '@/composables/useBackendHealth'

const { status, health, error, check } = useBackendHealth()

const statusLabel = computed(() => {
  if (status.value === 'online') {
    return 'Backend en ligne'
  }
  if (status.value === 'offline') {
    return 'Backend hors ligne'
  }
  return 'Vérification du backend…'
})

const statusClass = computed(() => {
  if (status.value === 'online') {
    return 'text-success'
  }
  if (status.value === 'offline') {
    return 'text-danger'
  }
  return 'text-muted'
})

onMounted(() => {
  void check()
})
</script>

<template>
  <div class="flex items-center gap-2">
    <p
      role="status"
      aria-live="polite"
      class="flex items-center gap-1.5 text-sm"
      :class="statusClass"
      :title="error ?? undefined"
    >
      <CircleCheck v-if="status === 'online'" class="h-4 w-4" aria-hidden="true" />
      <CircleX v-else-if="status === 'offline'" class="h-4 w-4" aria-hidden="true" />
      <RefreshCw v-else class="h-4 w-4 animate-spin" aria-hidden="true" />
      <span>{{ statusLabel }}</span>
      <span v-if="health" class="hidden text-muted sm:inline">· v{{ health.version }}</span>
    </p>
    <button
      type="button"
      class="rounded-md border border-border bg-surface p-1.5 text-muted hover:bg-neutral-surface hover:text-ink"
      aria-label="Vérifier à nouveau la connexion au backend"
      @click="check"
    >
      <RefreshCw class="h-4 w-4" aria-hidden="true" />
    </button>
  </div>
</template>
