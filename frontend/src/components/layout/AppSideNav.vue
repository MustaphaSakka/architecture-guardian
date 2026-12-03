<script setup lang="ts">
import { RouterLink } from 'vue-router'

import NavLinks from './NavLinks.vue'
</script>

<template>
  <aside class="flex flex-col border-r border-border bg-surface px-4 py-5">
    <RouterLink to="/" class="rounded-md px-2 py-1">
      <span class="block text-lg font-semibold text-ink">Architecture Guardian</span>
      <span class="mt-1 block text-xs text-muted">Gouvernance architecturale</span>
    </RouterLink>
    <nav class="mt-6" aria-label="Navigation principale">
      <NavLinks />
    </nav>
    <p class="mt-auto pt-6 text-xs text-muted">M7 · Interface de démonstration</p>
  </aside>
</template>
