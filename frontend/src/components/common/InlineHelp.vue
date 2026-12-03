<script setup lang="ts">
defineProps<{
  helpId: string
}>()
</script>

<template>
  <p :id="helpId" class="mt-1 text-xs text-muted">
    <slot />
  </p>
</template>
