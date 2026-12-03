<script setup lang="ts">
import EvidenceList from '@/components/analysis/EvidenceList.vue'
import GroundedBadge from '@/components/analysis/GroundedBadge.vue'
import ReferenceList from '@/components/analysis/ReferenceList.vue'
import SeverityBadge from '@/components/common/SeverityBadge.vue'
import { confidencePercent } from '@/features/analysis/presentation'
import type { ElementReport, RiskReport } from '@/types/api'

defineProps<{
  risk: RiskReport
  elementsById: Map<string, ElementReport>
}>()
</script>

<template>
  <article class="rounded-md border border-border bg-surface p-3">
    <div class="flex flex-wrap items-center gap-2">
      <span class="font-mono text-xs text-muted">{{ risk.id }}</span>
      <h4 class="text-sm font-semibold text-ink">{{ risk.title }}</h4>
      <SeverityBadge :severity="risk.severity" />
      <GroundedBadge :grounded="risk.grounded" />
      <span class="text-xs text-muted">Confiance : {{ confidencePercent(risk.confidence) }}</span>
    </div>

    <dl class="mt-2 grid gap-2 text-sm">
      <div>
        <dt class="text-muted">Description</dt>
        <dd class="text-ink">{{ risk.description }}</dd>
      </div>
      <div>
        <dt class="text-muted">Recommandation</dt>
        <dd class="text-ink">{{ risk.recommendation }}</dd>
      </div>
    </dl>

    <div class="mt-2">
      <ReferenceList
        :element-ids="risk.affected_element_ids"
        :relationship-ids="risk.affected_relationship_ids"
        :rule-ids="risk.related_rule_ids"
        :elements-by-id="elementsById"
      />
    </div>

    <div class="mt-2">
      <p class="text-xs font-semibold text-muted">Justification et preuves</p>
      <div class="mt-1">
        <EvidenceList :evidence="risk.evidence" :elements-by-id="elementsById" />
      </div>
    </div>
  </article>
</template>
