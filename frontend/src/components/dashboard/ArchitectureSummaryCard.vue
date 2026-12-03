<script setup lang="ts">
import { useId } from 'vue'
import { RouterLink } from 'vue-router'

import EmptyState from '@/components/common/EmptyState.vue'
import MetricCard from '@/components/common/MetricCard.vue'
import type { ArchitectureReport } from '@/types/api'

defineProps<{
  architecture: ArchitectureReport | null
  structurizrVersion: string | null
}>()

const headingId = useId()
</script>

<template>
  <EmptyState
    v-if="!architecture"
    title="Aucune architecture chargée"
    description="Chargez un workspace Structurizr DSL pour démarrer le parcours d'analyse."
  >
    <template #action>
      <RouterLink
        to="/architecture"
        class="inline-flex rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong"
      >
        Charger une architecture
      </RouterLink>
    </template>
  </EmptyState>

  <section
    v-else
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <div class="flex flex-wrap items-start justify-between gap-2">
      <h2 :id="headingId" class="text-base font-semibold text-ink">
        Dernière architecture chargée
      </h2>
      <RouterLink to="/architecture" class="text-sm font-semibold text-primary hover:underline">
        Ouvrir la page Architecture
      </RouterLink>
    </div>

    <div class="mt-4">
      <p class="text-lg font-semibold text-ink">{{ architecture.name }}</p>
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
</template>
