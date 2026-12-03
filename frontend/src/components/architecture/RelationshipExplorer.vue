<script setup lang="ts">
import { computed, ref, useId } from 'vue'

import { filterRelationships } from '@/features/architecture/exploration'
import type { ElementReport, RelationshipReport } from '@/types/api'

const props = defineProps<{
  elements: ElementReport[]
  relationships: RelationshipReport[]
}>()

const emit = defineEmits<{
  'select-element': [id: string]
}>()

const headingId = `relationships-heading-${useId()}`
const searchId = `relationship-search-${useId()}`
const searchHelpId = `relationship-search-help-${useId()}`

const query = ref('')

const byId = computed(() => new Map(props.elements.map((element) => [element.id, element])))
const filtered = computed(() => filterRelationships(props.relationships, query.value, byId.value))
const resultLabel = computed(() => {
  const count = filtered.value.length
  return `${count} relation${count > 1 ? 's' : ''} affichée${count > 1 ? 's' : ''}`
})

function endpointName(id: string): string {
  return byId.value.get(id)?.name ?? `${id} (élément non chargé)`
}

function endpointExists(id: string): boolean {
  return byId.value.has(id)
}

function selectEndpoint(id: string): void {
  emit('select-element', id)
}
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <h2 :id="headingId" class="text-base font-semibold text-ink">Relations C4</h2>
    <p class="mt-1 text-sm text-muted">
      Source, destination, description et technologie déclarées dans le modèle.
    </p>

    <div class="mt-4">
      <label :for="searchId" class="block text-sm font-medium text-ink">
        Rechercher une relation
      </label>
      <input
        :id="searchId"
        v-model="query"
        type="search"
        autocomplete="off"
        spellcheck="false"
        placeholder="Source, destination ou description"
        class="mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted/70"
        :aria-describedby="searchHelpId"
      />
      <p :id="searchHelpId" class="mt-1 text-xs text-muted">
        Recherche sur la source, la destination ou la description.
      </p>
    </div>

    <p role="status" aria-live="polite" class="mt-3 text-sm text-muted">{{ resultLabel }}</p>

    <p v-if="relationships.length === 0" class="mt-3 text-sm text-muted">
      Aucune relation déclarée.
    </p>
    <p v-else-if="filtered.length === 0" class="mt-3 text-sm text-muted">
      Aucune relation ne correspond à la recherche.
    </p>

    <ul v-else class="mt-3 space-y-2">
      <li
        v-for="relationship in filtered"
        :key="relationship.id"
        class="rounded-md border border-border p-3"
      >
        <dl class="grid gap-2 text-sm sm:grid-cols-2">
          <div>
            <dt class="text-muted">Source</dt>
            <dd class="text-ink">
              <button
                v-if="endpointExists(relationship.source_id)"
                type="button"
                class="font-semibold text-primary hover:underline"
                :aria-label="`Voir l'élément ${endpointName(relationship.source_id)}`"
                @click="selectEndpoint(relationship.source_id)"
              >
                {{ endpointName(relationship.source_id) }}
              </button>
              <span v-else class="break-all">
                {{ relationship.source_id }}
                <span class="text-muted">(élément non chargé)</span>
              </span>
            </dd>
          </div>
          <div>
            <dt class="text-muted">Destination</dt>
            <dd class="text-ink">
              <button
                v-if="endpointExists(relationship.destination_id)"
                type="button"
                class="font-semibold text-primary hover:underline"
                :aria-label="`Voir l'élément ${endpointName(relationship.destination_id)}`"
                @click="selectEndpoint(relationship.destination_id)"
              >
                {{ endpointName(relationship.destination_id) }}
              </button>
              <span v-else class="break-all">
                {{ relationship.destination_id }}
                <span class="text-muted">(élément non chargé)</span>
              </span>
            </dd>
          </div>
          <div v-if="relationship.description">
            <dt class="text-muted">Description</dt>
            <dd class="text-ink">{{ relationship.description }}</dd>
          </div>
          <div v-if="relationship.technology">
            <dt class="text-muted">Technologie</dt>
            <dd class="text-ink">{{ relationship.technology }}</dd>
          </div>
          <div>
            <dt class="text-muted">Relation</dt>
            <dd class="break-all font-mono text-xs text-ink">{{ relationship.id }}</dd>
          </div>
        </dl>
      </li>
    </ul>
  </section>
</template>
