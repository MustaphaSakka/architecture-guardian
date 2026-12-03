<script setup lang="ts">
import { computed, nextTick, ref, useId } from 'vue'

import HypothesisCard from '@/components/analysis/HypothesisCard.vue'
import MissingInformationCard from '@/components/analysis/MissingInformationCard.vue'
import ObservationCard from '@/components/analysis/ObservationCard.vue'
import RecommendationCard from '@/components/analysis/RecommendationCard.vue'
import RiskCard from '@/components/analysis/RiskCard.vue'
import {
  ALL_CATEGORIES,
  ALL_ELEMENTS,
  ALL_SEVERITIES,
  CATEGORY_OPTIONS,
  defaultAnalysisFilters,
  elementFilterOptions,
  filterHypotheses,
  filterMissingInformation,
  filterObservations,
  filterRecommendations,
  filterRisks,
  hasActiveAnalysisFilters,
  isCategoryVisible,
  riskSeverityOptions,
  type AnalysisCategory,
  type AnalysisFilters,
} from '@/features/analysis/filters'
import { sortRisksBySeverity } from '@/features/analysis/presentation'
import type { AiAnalysisReport, ElementReport, RiskSeverity } from '@/types/api'

const props = defineProps<{
  analysis: AiAnalysisReport
  elementsById: Map<string, ElementReport>
}>()

const headingId = `analysis-results-${useId()}`
const searchId = `analysis-search-${useId()}`
const searchHelpId = `analysis-search-help-${useId()}`
const categoryId = `analysis-category-${useId()}`
const severityId = `analysis-severity-${useId()}`
const elementId = `analysis-element-${useId()}`
const risksHeadingId = `analysis-risks-${useId()}`
const recommendationsHeadingId = `analysis-recommendations-${useId()}`
const observationsHeadingId = `analysis-observations-${useId()}`
const hypothesesHeadingId = `analysis-hypotheses-${useId()}`
const missingHeadingId = `analysis-missing-${useId()}`

const query = ref('')
const category = ref<AnalysisCategory | typeof ALL_CATEGORIES>(ALL_CATEGORIES)
const severity = ref<RiskSeverity | typeof ALL_SEVERITIES>(ALL_SEVERITIES)
const selectedElementId = ref<string>(ALL_ELEMENTS)
const searchInput = ref<HTMLInputElement | null>(null)

const filters = computed<AnalysisFilters>(() => ({
  query: query.value,
  category: category.value,
  severity: severity.value,
  elementId: selectedElementId.value,
}))

const risks = computed(() => sortRisksBySeverity(filterRisks(props.analysis.risks, filters.value)))
const recommendations = computed(() =>
  filterRecommendations(props.analysis.recommendations, filters.value),
)
const observations = computed(() => filterObservations(props.analysis.observations, filters.value))
const hypotheses = computed(() => filterHypotheses(props.analysis.hypotheses, filters.value))
const missingInformation = computed(() =>
  filterMissingInformation(props.analysis.missing_information, filters.value),
)

const severityOptions = computed(() => riskSeverityOptions(props.analysis))
const elementOptions = computed(() => elementFilterOptions(props.analysis, props.elementsById))
const hasFilters = computed(() => hasActiveAnalysisFilters(filters.value))
const visibleCount = computed(() => {
  let count = 0
  if (isCategoryVisible(filters.value, 'risks')) count += risks.value.length
  if (isCategoryVisible(filters.value, 'recommendations')) {
    count += recommendations.value.length
  }
  if (isCategoryVisible(filters.value, 'observations')) {
    count += observations.value.length
  }
  if (isCategoryVisible(filters.value, 'hypotheses')) {
    count += hypotheses.value.length
  }
  if (isCategoryVisible(filters.value, 'missing_information')) {
    count += missingInformation.value.length
  }
  return count
})
const resultLabel = computed(() => {
  const count = visibleCount.value
  return `${count} résultat${count > 1 ? 's' : ''} affiché${count > 1 ? 's' : ''}`
})

function emptyMessage(total: number, empty: string, noMatch: string): string {
  return total === 0 ? empty : noMatch
}

function resetFilters(): void {
  const defaults = defaultAnalysisFilters()
  query.value = defaults.query
  category.value = defaults.category
  severity.value = defaults.severity
  selectedElementId.value = defaults.elementId
  void nextTick(() => searchInput.value?.focus())
}
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <h2 :id="headingId" class="text-base font-semibold text-ink">Résultats de l'analyse M4</h2>
    <p class="mt-1 text-sm text-muted">
      Résultats consultatifs. M3 reste l'autorité pour la conformité et la Quality Gate.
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
          placeholder="Risque, recommandation, observation…"
          class="mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted/70"
          :aria-describedby="searchHelpId"
        />
        <p :id="searchHelpId" class="mt-1 text-xs text-muted">
          Recherche insensible à la casse et aux accents.
        </p>
      </div>

      <div>
        <label :for="categoryId" class="block text-sm font-medium text-ink">Catégorie</label>
        <select
          :id="categoryId"
          v-model="category"
          class="mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink"
        >
          <option v-for="option in CATEGORY_OPTIONS" :key="option.value" :value="option.value">
            {{ option.label }}
          </option>
        </select>
      </div>

      <div v-if="severityOptions.length > 0">
        <label :for="severityId" class="block text-sm font-medium text-ink">
          Sévérité / priorité
        </label>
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

      <div v-if="elementOptions.length > 0">
        <label :for="elementId" class="block text-sm font-medium text-ink">Élément C4</label>
        <select
          :id="elementId"
          v-model="selectedElementId"
          class="mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink"
        >
          <option v-for="option in elementOptions" :key="option.value" :value="option.value">
            {{ option.label }} ({{ option.count }})
          </option>
        </select>
      </div>
    </div>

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

    <section
      v-if="isCategoryVisible(filters, 'risks')"
      class="mt-4"
      :aria-labelledby="risksHeadingId"
    >
      <div class="flex flex-wrap items-center gap-2">
        <h3 :id="risksHeadingId" class="text-sm font-semibold text-ink">Risques architecturaux</h3>
        <span class="text-xs text-muted">{{ risks.length }} / {{ analysis.risks.length }}</span>
      </div>
      <p v-if="risks.length === 0" class="mt-2 text-sm text-muted">
        {{
          emptyMessage(
            analysis.risks.length,
            'Aucun risque identifié.',
            'Aucun risque ne correspond aux filtres.',
          )
        }}
      </p>
      <ul v-else class="mt-2 space-y-2">
        <li v-for="risk in risks" :key="risk.id">
          <RiskCard :risk="risk" :elements-by-id="elementsById" />
        </li>
      </ul>
    </section>

    <section
      v-if="isCategoryVisible(filters, 'recommendations')"
      class="mt-4"
      :aria-labelledby="recommendationsHeadingId"
    >
      <div class="flex flex-wrap items-center gap-2">
        <h3 :id="recommendationsHeadingId" class="text-sm font-semibold text-ink">
          Recommandations
        </h3>
        <span class="text-xs text-muted">
          {{ recommendations.length }} / {{ analysis.recommendations.length }}
        </span>
      </div>
      <p v-if="recommendations.length === 0" class="mt-2 text-sm text-muted">
        {{
          emptyMessage(
            analysis.recommendations.length,
            'Aucune recommandation identifiée.',
            'Aucune recommandation ne correspond aux filtres.',
          )
        }}
      </p>
      <ul v-else class="mt-2 space-y-2">
        <li v-for="recommendation in recommendations" :key="recommendation.id">
          <RecommendationCard :recommendation="recommendation" :elements-by-id="elementsById" />
        </li>
      </ul>
    </section>

    <section
      v-if="isCategoryVisible(filters, 'observations')"
      class="mt-4"
      :aria-labelledby="observationsHeadingId"
    >
      <div class="flex flex-wrap items-center gap-2">
        <h3 :id="observationsHeadingId" class="text-sm font-semibold text-ink">Observations</h3>
        <span class="text-xs text-muted">
          {{ observations.length }} / {{ analysis.observations.length }}
        </span>
      </div>
      <p v-if="observations.length === 0" class="mt-2 text-sm text-muted">
        {{
          emptyMessage(
            analysis.observations.length,
            'Aucune observation.',
            'Aucune observation ne correspond aux filtres.',
          )
        }}
      </p>
      <ul v-else class="mt-2 space-y-2">
        <li v-for="observation in observations" :key="observation.id">
          <ObservationCard :observation="observation" :elements-by-id="elementsById" />
        </li>
      </ul>
    </section>

    <section
      v-if="isCategoryVisible(filters, 'hypotheses')"
      class="mt-4"
      :aria-labelledby="hypothesesHeadingId"
    >
      <div class="flex flex-wrap items-center gap-2">
        <h3 :id="hypothesesHeadingId" class="text-sm font-semibold text-ink">Hypothèses</h3>
        <span class="text-xs text-muted">
          {{ hypotheses.length }} / {{ analysis.hypotheses.length }}
        </span>
      </div>
      <p v-if="hypotheses.length === 0" class="mt-2 text-sm text-muted">
        {{
          emptyMessage(
            analysis.hypotheses.length,
            'Aucune hypothèse.',
            'Aucune hypothèse ne correspond aux filtres.',
          )
        }}
      </p>
      <ul v-else class="mt-2 space-y-2">
        <li v-for="hypothesis in hypotheses" :key="hypothesis.id">
          <HypothesisCard :hypothesis="hypothesis" :elements-by-id="elementsById" />
        </li>
      </ul>
    </section>

    <section
      v-if="isCategoryVisible(filters, 'missing_information')"
      class="mt-4"
      :aria-labelledby="missingHeadingId"
    >
      <div class="flex flex-wrap items-center gap-2">
        <h3 :id="missingHeadingId" class="text-sm font-semibold text-ink">
          Informations manquantes
        </h3>
        <span class="text-xs text-muted">
          {{ missingInformation.length }} / {{ analysis.missing_information.length }}
        </span>
      </div>
      <p v-if="missingInformation.length === 0" class="mt-2 text-sm text-muted">
        {{
          emptyMessage(
            analysis.missing_information.length,
            'Aucune information manquante.',
            'Aucune information manquante ne correspond aux filtres.',
          )
        }}
      </p>
      <ul v-else class="mt-2 space-y-2">
        <li v-for="item in missingInformation" :key="item.id">
          <MissingInformationCard :item="item" :elements-by-id="elementsById" />
        </li>
      </ul>
    </section>
  </section>
</template>
