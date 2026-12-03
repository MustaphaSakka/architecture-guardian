<script setup lang="ts">
import { ref, watch } from 'vue'

import { useRoute } from 'vue-router'

import AppHeader from './AppHeader.vue'
import AppSideNav from './AppSideNav.vue'
import MobileNav from './MobileNav.vue'
import SkipLink from './SkipLink.vue'

const route = useRoute()
const navOpen = ref(false)

watch(
  () => route.fullPath,
  () => {
    navOpen.value = false
  },
)
</script>

<template>
  <div class="min-h-screen bg-canvas">
    <SkipLink />
    <div class="mx-auto flex min-h-screen max-w-[90rem] flex-col lg:flex-row">
      <AppSideNav class="hidden lg:flex lg:w-64 lg:shrink-0" />
      <div class="flex min-w-0 flex-1 flex-col">
        <AppHeader :nav-open="navOpen" @toggle-nav="navOpen = !navOpen" />
        <MobileNav id="mobile-navigation" :open="navOpen" @close="navOpen = false" />
        <main id="main-content" tabindex="-1" class="flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <slot />
        </main>
      </div>
    </div>
  </div>
</template>
