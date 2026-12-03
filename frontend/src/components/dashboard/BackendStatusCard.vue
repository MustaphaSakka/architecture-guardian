<script setup lang="ts">
import { CircleCheck, CircleX, RefreshCw } from '@lucide/vue'
import { computed, useId } from 'vue'

import type { BackendStatus } from '@/composables/useBackendHealth'
import type { HealthResponse } from '@/types/api'

const props = defineProps<{
  status: BackendStatus
  health: HealthResponse | null
  error: string | null
}>()

defineEmits<{
  refresh: []
}>()

const headingId = useId()

const statusMeta = computed(() => {
  if (props.status === 'online') {
    return { label: 'En ligne', className: 'text-success' }
  }
  if (props.status === 'offline') {
    return { label: 'Hors ligne', className: 'text-danger' }
  }
  return { label: 'Vérification…', className: 'text-muted' }
})
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0">
        <h2 :id="headingId" class="text-base font-semibold text-ink">Backend</h2>
        <p
          role="status"
          aria-live="polite"
          class="mt-2 flex items-center gap-2 text-sm font-medium"
          :class="statusMeta.className"
          :data-backend-status="status"
        >
          <CircleCheck v-if="status === 'online'" class="h-4 w-4" aria-hidden="true" />
          <CircleX v-else-if="status === 'offline'" class="h-4 w-4" aria-hidden="true" />
          <RefreshCw v-else class="h-4 w-4 animate-spin" aria-hidden="true" />
          <span>{{ statusMeta.label }}</span>
        </p>
      </div>
      <button
        type="button"
        class="rounded-md border border-border bg-surface p-2 text-muted hover:bg-neutral-surface hover:text-ink disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="status === 'checking'"
        aria-label="Rafraîchir l'état du backend"
        @click="$emit('refresh')"
      >
        <RefreshCw class="h-4 w-4" aria-hidden="true" />
      </button>
    </div>

    <dl v-if="status === 'online' && health" class="mt-4 space-y-2 text-sm">
      <div class="flex items-center justify-between gap-3">
        <dt class="text-muted">Application</dt>
        <dd class="text-right font-medium text-ink">{{ health.application }}</dd>
      </div>
      <div class="flex items-center justify-between gap-3">
        <dt class="text-muted">Version</dt>
        <dd class="text-right font-medium text-ink">{{ health.version }}</dd>
      </div>
      <div class="flex items-center justify-between gap-3">
        <dt class="text-muted">Environnement</dt>
        <dd class="text-right font-medium text-ink">{{ health.environment }}</dd>
      </div>
    </dl>

    <template v-else-if="status === 'offline'">
      <p class="mt-4 text-sm text-danger">{{ error ?? 'Le backend ne répond pas.' }}</p>
      <p class="mt-1 text-sm text-muted">Démarrez l'API M6 puis utilisez le bouton Rafraîchir.</p>
    </template>

    <p v-else class="mt-4 text-sm text-muted">Vérification de la connexion au backend.</p>
  </section>
</template>
