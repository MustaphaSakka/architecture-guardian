<script setup lang="ts">
import { RouterLink } from 'vue-router'

defineProps<{
  elementId: string
  elementName: string | null
}>()
</script>

<template>
  <span class="inline-flex flex-wrap items-baseline gap-1">
    <template v-if="elementName">
      <RouterLink
        :to="{ path: '/architecture', query: { element: elementId } }"
        class="font-semibold text-primary hover:underline"
      >
        {{ elementName }}
      </RouterLink>
      <span class="font-mono text-xs text-muted">({{ elementId }})</span>
    </template>
    <span v-else class="break-all font-mono text-xs text-muted">
      {{ elementId }} (élément non chargé)
    </span>
  </span>
</template>
