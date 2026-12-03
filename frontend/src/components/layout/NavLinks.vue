<script setup lang="ts">
import type { Component } from 'vue'

import { Building2, ClipboardCheck, FileText, LayoutDashboard, Sparkles } from '@lucide/vue'
import { RouterLink } from 'vue-router'

interface NavItem {
  label: string
  to: string
  icon: Component
}

const items: NavItem[] = [
  { label: 'Tableau de bord', to: '/', icon: LayoutDashboard },
  { label: 'Architecture', to: '/architecture', icon: Building2 },
  { label: 'Évaluation M3', to: '/evaluation', icon: ClipboardCheck },
  { label: 'Analyse M4', to: '/analysis', icon: Sparkles },
  { label: 'Rapport', to: '/report', icon: FileText },
]
</script>

<template>
  <ul class="space-y-1">
    <li v-for="item in items" :key="item.to">
      <RouterLink
        :to="item.to"
        class="group flex items-center gap-3 rounded-md px-3 py-2 text-sm text-muted transition-colors hover:bg-neutral-surface hover:text-ink"
        exact-active-class="bg-primary/10 font-semibold text-primary"
      >
        <component :is="item.icon" class="h-5 w-5 shrink-0" aria-hidden="true" />
        <span>{{ item.label }}</span>
      </RouterLink>
    </li>
  </ul>
</template>
