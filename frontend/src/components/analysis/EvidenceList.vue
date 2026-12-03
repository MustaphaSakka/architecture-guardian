<script setup lang="ts">
import ElementReferenceLink from '@/components/common/ElementReferenceLink.vue'
import AnalysisSourceBadge from '@/components/analysis/AnalysisSourceBadge.vue'
import type { ElementReport, EvidenceReport } from '@/types/api'

defineProps<{
  evidence: EvidenceReport[]
  elementsById: Map<string, ElementReport>
}>()
</script>

<template>
  <p v-if="evidence.length === 0" class="text-sm text-muted">Aucune preuve fournie.</p>

  <ul v-else class="space-y-2">
    <li
      v-for="(item, index) in evidence"
      :key="`${item.source}-${item.rule_id ?? 'none'}-${index}`"
      class="rounded-md border border-border p-2"
    >
      <div class="flex flex-wrap items-center gap-2">
        <AnalysisSourceBadge :source="item.source" />
        <span v-if="item.rule_id" class="font-mono text-xs text-muted">
          {{ item.rule_id }}
        </span>
      </div>
      <p class="mt-1 text-sm text-ink">{{ item.description }}</p>
      <div v-if="item.element_id || item.relationship_id" class="mt-1 flex flex-wrap gap-2">
        <ElementReferenceLink
          v-if="item.element_id"
          :element-id="item.element_id"
          :element-name="elementsById.get(item.element_id)?.name ?? null"
        />
        <span v-if="item.relationship_id" class="font-mono text-xs text-muted">
          Relation : {{ item.relationship_id }}
        </span>
      </div>
    </li>
  </ul>
</template>
