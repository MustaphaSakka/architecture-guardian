<script setup lang="ts">
import { computed, nextTick, ref, useId } from 'vue'

import RuleResultItem from '@/components/evaluation/RuleResultItem.vue'
import {
  ALL_SEVERITIES,
  ALL_STATUSES,
  filterRuleResults,
  hasActiveRuleFilters,
  severityFilterOptions,
  statusFilterOptions,
  type RuleFilters,
} from '@/features/evaluation/filters'
import type { ElementReport, EvaluationStatus, RuleResultReport, Severity } from '@/types/api'

const props = defineProps<{
  results: RuleResultReport[]
  blockingRuleIds: string[]
  elementsById: Map<string, ElementReport>
}>()

const headingId = `evaluation-results-${useId()}`
const searchId = `rule-search-${useId()}`
const searchHelpId = `rule-search-help-${useId()}`
const statusId = `rule-status-${useId()}`
const severityId = `rule-severity-${useId()}`

const query = ref('')
const status = ref<EvaluationStatus | typeof ALL_STATUSES>(ALL_STATUSES)
const severity = ref<Severity | typeof ALL_SEVERITIES>(ALL_SEVERITIES)
const blockingOnly = ref(false)
const searchInput = ref<HTMLInputElement | null>(null)

const blockingIds = computed(() => new Set(props.blockingRuleIds))
const filters = computed<RuleFilters>(() => ({
  query: query.value,
  status: status.value,
  severity: severity.value,
  blockingOnly: blockingOnly.value,
}))
const statusOptions = computed(() => statusFilterOptions(props.results))
const severityOptions = computed(() => severityFilterOptions(props.results))
const hasFilters = computed(() => hasActiveRuleFilters(filters.value))
const filtered = computed(() => filterRuleResults(props.results, filters.value, blockingIds.value))
const resultLabel = computed(() => {
  const count = filtered.value.length
  return `${count} résultat${count > 1 ? 's' : ''} affiché${count > 1 ? 's' : ''}`
})

function resetFilters(): void {
  query.value = ''
  status.value = ALL_STATUSES
  severity.value = ALL_SEVERITIES
  blockingOnly.value = false
  void nextTick(() => searchInput.value?.focus())
}
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <h2 :id="headingId" class="text-base font-semibold text-ink">Résultats des règles</h2>
    <p class="mt-1 text-sm text-muted">
      Détail des résultats M3. Un FAIL est un résultat métier valide, pas une erreur technique.
    </p>

    <div class="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <div>
        <label :for="searchId" class="block text-sm font-medium text-ink">Rechercher</label>
        <input
          :id="searchId"
          ref="searchInput"
          v-model="query"
          type="search"
          autocomplete="off"
          spellcheck="false"
          placeholder="Identifiant, nom, description ou message"
          class="mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted/70"
          :aria-describedby="searchHelpId"
        />
        <p :id="searchHelpId" class="mt-1 text-xs text-muted">
          Recherche insensible à la casse et aux accents.
        </p>
      </div>

      <div>
        <label :for="statusId" class="block text-sm font-medium text-ink">Statut</label>
        <select
          :id="statusId"
          v-model="status"
          class="mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink"
        >
          <option v-for="option in statusOptions" :key="option.value" :value="option.value">
            {{ option.label }} ({{ option.count }})
          </option>
        </select>
      </div>

      <div>
        <label :for="severityId" class="block text-sm font-medium text-ink">Sévérité</label>
        <select
          :id="severityId"
          v-model="severity"
          class="mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink"
        >
          <option v-for="option in severityOptions" :key="option.value" :value="option.value">
            {{ option.label }} ({{ option.count }})
          </option>
        </select>
      </div>

      <div v-if="blockingRuleIds.length > 0" class="flex items-end">
        <label class="flex items-center gap-2 text-sm text-ink">
          <input v-model="blockingOnly" type="checkbox" class="h-4 w-4" />
          Uniquement les bloquantes
        </label>
      </div>
    </div>

    <p class="mt-2 text-xs text-muted">
      Le filtre par catégorie n'est pas disponible : le rapport M3 n'expose pas la catégorie des
      règles.
    </p>

    <div class="mt-3 flex flex-wrap items-center justify-between gap-2">
      <p role="status" aria-live="polite" class="text-sm text-muted">{{ resultLabel }}</p>
      <button
        v-if="hasFilters"
        type="button"
        class="rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-ink hover:bg-neutral-surface"
        @click="resetFilters"
      >
        Réinitialiser les filtres
      </button>
    </div>

    <p v-if="results.length === 0" class="mt-3 text-sm text-muted">Aucun résultat de règle.</p>
    <p v-else-if="filtered.length === 0" class="mt-3 text-sm text-muted">
      Aucun résultat ne correspond aux filtres.
    </p>

    <ul v-else class="mt-3 space-y-2">
      <li v-for="result in filtered" :key="result.rule_id">
        <RuleResultItem
          :result="result"
          :blocking="blockingIds.has(result.rule_id)"
          :elements-by-id="elementsById"
        />
      </li>
    </ul>
  </section>
</template>
