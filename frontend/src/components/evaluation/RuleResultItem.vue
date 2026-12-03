<script setup lang="ts">
import { computed } from 'vue'

import ElementReferenceLink from '@/components/evaluation/ElementReferenceLink.vue'
import SeverityBadge from '@/components/common/SeverityBadge.vue'
import StatusBadge from '@/components/common/StatusBadge.vue'
import { findingSubjectLabel } from '@/features/evaluation/presentation'
import type { ElementReport, RuleResultReport } from '@/types/api'

const props = defineProps<{
  result: RuleResultReport
  blocking: boolean
  elementsById: Map<string, ElementReport>
}>()

const contextEntries = computed(() => Object.entries(props.result.context))

function elementName(id: string): string | null {
  return props.elementsById.get(id)?.name ?? null
}

function findingContextEntries(context: Record<string, string>): [string, string][] {
  return Object.entries(context)
}
</script>

<template>
  <details
    class="rounded-md border bg-surface"
    :class="blocking ? 'border-danger/40' : 'border-border'"
  >
    <summary class="flex cursor-pointer flex-wrap items-center gap-2 p-3">
      <span class="font-mono text-xs text-muted">{{ result.rule_id }}</span>
      <span class="text-sm font-semibold text-ink">{{ result.rule_name }}</span>
      <StatusBadge :status="result.status" />
      <SeverityBadge :severity="result.severity" />
      <span
        v-if="blocking"
        class="inline-flex items-center rounded-full border border-danger/30 bg-danger-surface px-2.5 py-0.5 text-xs font-semibold text-danger"
      >
        Bloquante
      </span>
    </summary>

    <div class="border-t border-border p-3 text-sm">
      <dl class="grid gap-2">
        <div>
          <dt class="text-muted">Description</dt>
          <dd class="text-ink">{{ result.description }}</dd>
        </div>
        <div>
          <dt class="text-muted">Message</dt>
          <dd class="text-ink">{{ result.message }}</dd>
        </div>
        <div v-if="result.recommendation">
          <dt class="text-muted">Recommandation</dt>
          <dd class="text-ink">{{ result.recommendation }}</dd>
        </div>
        <div>
          <dt class="text-muted">Version de la règle</dt>
          <dd class="text-ink">{{ result.rule_version }}</dd>
        </div>
      </dl>

      <div v-if="result.element_ids.length" class="mt-3">
        <h3 class="text-sm font-semibold text-ink">Éléments concernés</h3>
        <ul class="mt-1 space-y-1">
          <li v-for="elementId in result.element_ids" :key="elementId">
            <ElementReferenceLink :element-id="elementId" :element-name="elementName(elementId)" />
          </li>
        </ul>
      </div>

      <div v-if="result.relationship_ids.length" class="mt-3">
        <h3 class="text-sm font-semibold text-ink">Relations concernées</h3>
        <ul class="mt-1 space-y-1">
          <li
            v-for="relationshipId in result.relationship_ids"
            :key="relationshipId"
            class="break-all font-mono text-xs text-muted"
          >
            {{ relationshipId }}
          </li>
        </ul>
      </div>

      <div v-if="result.findings.length" class="mt-3">
        <h3 class="text-sm font-semibold text-ink">Constats détaillés</h3>
        <ul class="mt-1 space-y-2">
          <li
            v-for="(finding, index) in result.findings"
            :key="`${finding.subject}-${finding.subject_id ?? 'none'}-${index}`"
            class="rounded-md border border-border p-2"
          >
            <p class="text-ink">
              <span class="font-semibold">{{ findingSubjectLabel(finding.subject) }}</span>
              <span v-if="finding.subject_id" class="ml-1 font-mono text-xs text-muted">
                {{ finding.subject_id }}
              </span>
            </p>
            <p class="mt-0.5 text-ink">{{ finding.message }}</p>
            <p v-if="finding.subject === 'ELEMENT' && finding.subject_id" class="mt-1">
              <ElementReferenceLink
                :element-id="finding.subject_id ?? ''"
                :element-name="elementName(finding.subject_id ?? '')"
              />
            </p>
            <dl
              v-if="findingContextEntries(finding.context).length"
              class="mt-1 grid gap-0.5 text-xs"
            >
              <div v-for="[key, value] in findingContextEntries(finding.context)" :key="key">
                <dt class="inline text-muted">{{ key }} :</dt>
                <dd class="inline text-ink">{{ value }}</dd>
              </div>
            </dl>
          </li>
        </ul>
      </div>

      <div v-if="contextEntries.length" class="mt-3">
        <h3 class="text-sm font-semibold text-ink">Contexte</h3>
        <dl class="mt-1 grid gap-0.5 text-xs">
          <div v-for="[key, value] in contextEntries" :key="key">
            <dt class="inline text-muted">{{ key }} :</dt>
            <dd class="inline text-ink">{{ value }}</dd>
          </div>
        </dl>
      </div>
    </div>
  </details>
</template>
