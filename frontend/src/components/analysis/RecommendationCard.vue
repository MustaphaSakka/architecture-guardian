<script setup lang="ts">
import EvidenceList from '@/components/analysis/EvidenceList.vue'
import GroundedBadge from '@/components/analysis/GroundedBadge.vue'
import ReferenceList from '@/components/analysis/ReferenceList.vue'
import SeverityBadge from '@/components/common/SeverityBadge.vue'
import type { ElementReport, RecommendationReport } from '@/types/api'

defineProps<{
  recommendation: RecommendationReport
  elementsById: Map<string, ElementReport>
}>()
</script>

<template>
  <article class="rounded-md border border-border bg-surface p-3">
    <div class="flex flex-wrap items-center gap-2">
      <span class="font-mono text-xs text-muted">{{ recommendation.id }}</span>
      <h4 class="text-sm font-semibold text-ink">{{ recommendation.title }}</h4>
      <span class="text-xs text-muted">Priorité</span>
      <SeverityBadge :severity="recommendation.priority" />
      <GroundedBadge :grounded="recommendation.grounded" />
    </div>

    <p class="mt-2 text-sm text-ink">{{ recommendation.description }}</p>

    <p v-if="recommendation.related_risk_ids.length" class="mt-2 text-xs text-muted">
      Risques associés :
      <span class="font-mono">{{ recommendation.related_risk_ids.join(', ') }}</span>
    </p>

    <div class="mt-2">
      <ReferenceList
        :element-ids="recommendation.affected_element_ids"
        :relationship-ids="recommendation.affected_relationship_ids"
        :rule-ids="recommendation.related_rule_ids"
        :elements-by-id="elementsById"
      />
    </div>

    <div class="mt-2">
      <p class="text-xs font-semibold text-muted">Justification et preuves</p>
      <div class="mt-1">
        <EvidenceList :evidence="recommendation.evidence" :elements-by-id="elementsById" />
      </div>
    </div>
  </article>
</template>
