<script setup lang="ts">
import ElementReferenceLink from '@/components/common/ElementReferenceLink.vue'
import type { ElementReport } from '@/types/api'

defineProps<{
  elementIds: string[]
  relationshipIds: string[]
  ruleIds: string[]
  elementsById: Map<string, ElementReport>
}>()
</script>

<template>
  <p
    v-if="!elementIds.length && !relationshipIds.length && !ruleIds.length"
    class="text-sm text-muted"
  >
    Aucune référence fournie.
  </p>

  <div v-else class="space-y-2 text-sm">
    <div v-if="elementIds.length">
      <p class="text-xs font-semibold text-muted">Éléments concernés</p>
      <ul class="mt-1 flex flex-wrap gap-x-3 gap-y-1">
        <li v-for="elementId in elementIds" :key="elementId">
          <ElementReferenceLink
            :element-id="elementId"
            :element-name="elementsById.get(elementId)?.name ?? null"
          />
        </li>
      </ul>
    </div>

    <div v-if="relationshipIds.length">
      <p class="text-xs font-semibold text-muted">Relations concernées</p>
      <ul class="mt-1 flex flex-wrap gap-2">
        <li
          v-for="relationshipId in relationshipIds"
          :key="relationshipId"
          class="break-all font-mono text-xs text-muted"
        >
          {{ relationshipId }}
        </li>
      </ul>
    </div>

    <div v-if="ruleIds.length">
      <p class="text-xs font-semibold text-muted">Règles associées</p>
      <ul class="mt-1 flex flex-wrap gap-2">
        <li v-for="ruleId in ruleIds" :key="ruleId" class="font-mono text-xs text-muted">
          {{ ruleId }}
        </li>
      </ul>
    </div>
  </div>
</template>
