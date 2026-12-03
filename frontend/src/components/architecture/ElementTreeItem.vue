<script setup lang="ts">
import { computed } from 'vue'

import { elementDomId } from '@/features/architecture/exploration'
import { elementTypeLabel } from '@/features/architecture/presentation'
import type { ElementReport } from '@/types/api'

defineOptions({ name: 'ElementTreeItem' })

const props = defineProps<{
  element: ElementReport
  childrenByParent: Record<string, ElementReport[]>
  selectedId: string | null
  depth: number
}>()

defineEmits<{
  select: [id: string]
}>()

const children = computed(() => props.childrenByParent[props.element.id] ?? [])
const canRenderChildren = computed(() => children.value.length > 0 && props.depth < 12)
</script>

<template>
  <li>
    <button
      :id="elementDomId(element.id)"
      type="button"
      class="flex w-full items-start justify-between gap-3 rounded-md border px-2 py-1.5 text-left"
      :class="
        selectedId === element.id
          ? 'border-primary/40 bg-primary/10 text-primary'
          : 'border-transparent text-ink hover:bg-neutral-surface'
      "
      :aria-pressed="selectedId === element.id"
      @click="$emit('select', element.id)"
    >
      <span class="min-w-0">
        <span class="block truncate text-sm font-medium">{{ element.name }}</span>
        <span class="mt-0.5 block text-xs text-muted">{{ elementTypeLabel(element.type) }}</span>
      </span>
      <span v-if="element.technology" class="shrink-0 text-xs text-muted">
        {{ element.technology }}
      </span>
    </button>

    <ul v-if="canRenderChildren" class="ml-4 mt-1 space-y-1 border-l border-border pl-3">
      <ElementTreeItem
        v-for="child in children"
        :key="child.id"
        :element="child"
        :children-by-parent="childrenByParent"
        :selected-id="selectedId"
        :depth="depth + 1"
        @select="$emit('select', $event)"
      />
    </ul>
  </li>
</template>
