<script setup lang="ts">
import { onBeforeUnmount, watch } from 'vue'

import NavLinks from './NavLinks.vue'

const props = defineProps<{
  id: string
  open: boolean
}>()

const emit = defineEmits<{
  close: []
}>()

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') {
    event.preventDefault()
    emit('close')
  }
}

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) {
      document.addEventListener('keydown', onKeydown)
    } else {
      document.removeEventListener('keydown', onKeydown)
    }
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <div v-show="open" :id="id" class="border-b border-border bg-surface px-4 py-3 lg:hidden">
    <nav aria-label="Navigation mobile">
      <NavLinks />
    </nav>
  </div>
</template>
