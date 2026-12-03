<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed, useId } from 'vue'

import DiagnosticList from '@/components/architecture/DiagnosticList.vue'
import MetricCard from '@/components/common/MetricCard.vue'
import { sortedElementTypeCounts, viewTypeLabel } from '@/features/architecture/presentation'
import type { ArchitectureReport, DiagnosticReport } from '@/types/api'

const props = defineProps<{
  architecture: ArchitectureReport
  structurizrVersion: string | null
  diagnostics: DiagnosticReport[]
}>()

const summaryHeadingId = `architecture-summary-${useId()}`
const typesHeadingId = `architecture-types-${useId()}`
const viewsHeadingId = `architecture-views-${useId()}`
const diagnosticsHeadingId = `architecture-diagnostics-${useId()}`
const explorationHeadingId = `architecture-exploration-${useId()}`

const typeCounts = computed(() => sortedElementTypeCounts(props.architecture.elements_by_type))
</script>

<template>
  <div class="space-y-4">
    <section
      class="rounded-md border border-border bg-surface p-4 sm:p-5"
      :aria-labelledby="summaryHeadingId"
    >
      <h2 :id="summaryHeadingId" class="text-base font-semibold text-ink">Architecture chargée</h2>

      <div class="mt-3">
        <p class="text-xl font-semibold text-ink">{{ architecture.name }}</p>
        <p v-if="architecture.description" class="mt-1 text-sm text-muted">
          {{ architecture.description }}
        </p>
      </div>

      <dl class="mt-4 grid gap-3 text-sm sm:grid-cols-2">
        <div class="flex items-baseline justify-between gap-3 sm:block">
          <dt class="text-muted">Identifiant</dt>
          <dd class="text-right font-medium text-ink sm:mt-1 sm:text-left">
            {{ architecture.id ?? 'Non renseigné' }}
          </dd>
        </div>
        <div class="flex items-baseline justify-between gap-3 sm:block">
          <dt class="text-muted">Chemin source</dt>
          <dd class="break-all text-right font-mono text-xs text-ink sm:mt-1 sm:text-left">
            {{ architecture.source_path }}
          </dd>
        </div>
        <div class="flex items-baseline justify-between gap-3 sm:block">
          <dt class="text-muted">Version Structurizr</dt>
          <dd class="text-right font-medium text-ink sm:mt-1 sm:text-left">
            {{ structurizrVersion ?? 'Non disponible' }}
          </dd>
        </div>
      </dl>

      <dl class="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3">
        <MetricCard label="Éléments" :value="architecture.counts.elements" />
        <MetricCard label="Relations" :value="architecture.counts.relationships" />
        <MetricCard label="Vues" :value="architecture.counts.views" />
      </dl>
    </section>

    <section
      class="rounded-md border border-border bg-surface p-4 sm:p-5"
      :aria-labelledby="typesHeadingId"
    >
      <h2 :id="typesHeadingId" class="text-base font-semibold text-ink">
        Répartition des éléments par type
      </h2>
      <p class="mt-1 text-sm text-muted">Compteurs exposés par le rapport de chargement.</p>

      <dl v-if="typeCounts.length > 0" class="mt-3 grid gap-2 sm:grid-cols-2">
        <div
          v-for="item in typeCounts"
          :key="item.type"
          class="flex items-center justify-between gap-3 rounded-md border border-border p-2.5"
        >
          <dt class="text-sm text-ink">{{ item.label }}</dt>
          <dd class="text-sm font-semibold tabular-nums text-ink">{{ item.count }}</dd>
        </div>
      </dl>
      <p v-else class="mt-3 text-sm text-muted">Aucun élément déclaré.</p>
    </section>

    <section
      class="rounded-md border border-border bg-surface p-4 sm:p-5"
      :aria-labelledby="viewsHeadingId"
    >
      <h2 :id="viewsHeadingId" class="text-base font-semibold text-ink">Vues C4</h2>

      <ul v-if="architecture.views.length > 0" class="mt-3 grid gap-2 sm:grid-cols-2">
        <li
          v-for="view in architecture.views"
          :key="view.key"
          class="rounded-md border border-border p-3"
        >
          <p class="text-sm font-semibold text-ink">{{ view.name }}</p>
          <dl class="mt-2 grid gap-1 text-xs text-muted sm:grid-cols-2">
            <div>
              <dt class="inline">Type :</dt>
              <dd class="inline text-ink">{{ viewTypeLabel(view.type) }}</dd>
            </div>
            <div>
              <dt class="inline">Clé :</dt>
              <dd class="inline font-mono text-ink">{{ view.key }}</dd>
            </div>
            <div>
              <dt class="inline">Environnement :</dt>
              <dd class="inline text-ink">{{ view.environment ?? 'Non renseigné' }}</dd>
            </div>
          </dl>
        </li>
      </ul>
      <p v-else class="mt-3 text-sm text-muted">Aucune vue C4 déclarée.</p>
    </section>

    <section
      class="rounded-md border border-border bg-surface p-4 sm:p-5"
      :aria-labelledby="diagnosticsHeadingId"
    >
      <h2 :id="diagnosticsHeadingId" class="text-base font-semibold text-ink">
        Diagnostics de mapping
      </h2>
      <div class="mt-3">
        <DiagnosticList :diagnostics="diagnostics" />
      </div>
    </section>

    <section
      class="rounded-md border border-border bg-surface p-4 sm:p-5"
      :aria-labelledby="explorationHeadingId"
    >
      <h2 :id="explorationHeadingId" class="text-base font-semibold text-ink">
        Exploration détaillée
      </h2>
      <p class="mt-2 flex gap-2 rounded-md border border-border bg-canvas p-3 text-sm text-muted">
        <Info class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>
          Le contrat REST actuel expose les compteurs, la répartition par type et les vues, mais pas
          la liste détaillée des éléments ni des relations. Cette exploration sera disponible
          lorsque le backend exposera ces données.
        </span>
      </p>
    </section>
  </div>
</template>
