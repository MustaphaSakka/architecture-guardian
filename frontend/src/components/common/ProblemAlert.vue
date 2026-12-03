<script setup lang="ts">
import { CircleAlert } from '@lucide/vue'

defineProps<{
  title: string
  detail: string
  code?: string | null
}>()
</script>

<template>
  <div role="alert" class="rounded-md border border-danger/30 bg-danger-surface p-4 text-danger">
    <div class="flex gap-3">
      <CircleAlert class="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
      <div class="min-w-0">
        <p class="font-semibold">{{ title }}</p>
        <p class="mt-1 text-sm">{{ detail }}</p>
        <p v-if="code" class="mt-2 font-mono text-xs">Code : {{ code }}</p>
      </div>
    </div>
  </div>
</template>
