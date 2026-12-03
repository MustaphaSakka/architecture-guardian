<script setup lang="ts">
import { Menu, X } from '@lucide/vue'

import HealthIndicator from './HealthIndicator.vue'

defineProps<{
  navOpen: boolean
}>()

defineEmits<{
  'toggle-nav': []
}>()
</script>

<template>
  <header
    class="flex items-center justify-between gap-3 border-b border-border bg-surface px-4 py-3 sm:px-6 lg:px-8"
  >
    <div class="flex min-w-0 items-center gap-3 lg:hidden">
      <button
        type="button"
        class="rounded-md border border-border bg-surface p-2 text-ink hover:bg-neutral-surface"
        :aria-expanded="navOpen"
        aria-controls="mobile-navigation"
        :aria-label="navOpen ? 'Fermer la navigation' : 'Ouvrir la navigation'"
        @click="$emit('toggle-nav')"
      >
        <X v-if="navOpen" class="h-5 w-5" aria-hidden="true" />
        <Menu v-else class="h-5 w-5" aria-hidden="true" />
      </button>
      <span class="truncate font-semibold text-ink">Architecture Guardian</span>
    </div>
    <p class="hidden text-sm text-muted lg:block">Gouvernance architecturale</p>
    <HealthIndicator />
  </header>
</template>
