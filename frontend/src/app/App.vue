<script setup lang="ts">
import { nextTick, watch } from 'vue'

import { useRoute } from 'vue-router'

import AppShell from '@/components/layout/AppShell.vue'

const route = useRoute()
let firstNavigation = true

watch(
  () => route.fullPath,
  async () => {
    if (firstNavigation) {
      firstNavigation = false
      return
    }
    await nextTick()
    document.getElementById('main-content')?.focus()
  },
)
</script>

<template>
  <AppShell>
    <RouterView />
  </AppShell>
</template>
