<script setup lang="ts">
import { ref, watch } from 'vue'

import ElementExplorer from '@/components/architecture/ElementExplorer.vue'
import RelationshipExplorer from '@/components/architecture/RelationshipExplorer.vue'
import type { ElementReport, RelationshipReport } from '@/types/api'

const props = withDefaults(
  defineProps<{
    elements: ElementReport[]
    relationships: RelationshipReport[]
    initialSelectedId?: string | null
  }>(),
  { initialSelectedId: null },
)

const selectedElementId = ref<string | null>(props.initialSelectedId)

watch(
  () => props.initialSelectedId,
  (id) => {
    selectedElementId.value = id
  },
)

function selectElement(id: string): void {
  selectedElementId.value = id
}
</script>

<template>
  <div class="space-y-4">
    <ElementExplorer
      :elements="elements"
      :relationships="relationships"
      :selected-id="selectedElementId"
      @select="selectElement"
      @close="selectedElementId = null"
    />
    <RelationshipExplorer
      :elements="elements"
      :relationships="relationships"
      @select-element="selectElement"
    />
  </div>
</template>
