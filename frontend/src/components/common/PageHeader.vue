<script setup lang="ts">
defineProps<{
  title: string
  description?: string
}>()
</script>

<template>
  <div>
    <h1 class="text-2xl font-semibold tracking-tight text-ink sm:text-3xl">{{ title }}</h1>
    <p v-if="description" class="mt-2 max-w-3xl text-sm text-muted sm:text-base">
      {{ description }}
    </p>
    <slot />
  </div>
</template>
