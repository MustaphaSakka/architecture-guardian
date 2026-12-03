<script setup lang="ts">
import { useId } from 'vue'

defineProps<{
  title: string
  description: string
}>()

const headingId = useId()
</script>

<template>
  <section
    class="rounded-md border border-dashed border-border bg-surface p-6 text-center sm:p-8"
    :aria-labelledby="headingId"
  >
    <h2 :id="headingId" class="text-lg font-semibold text-ink">{{ title }}</h2>
    <p class="mx-auto mt-2 max-w-prose text-sm text-muted">{{ description }}</p>
    <div v-if="$slots.action" class="mt-4">
      <slot name="action" />
    </div>
  </section>
</template>
