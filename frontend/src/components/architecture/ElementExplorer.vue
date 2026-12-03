<script setup lang="ts">
import { computed, nextTick, ref, useId, watch } from 'vue'

import ElementTreeItem from '@/components/architecture/ElementTreeItem.vue'
import {
  ALL_ELEMENT_TYPES,
  buildElementHierarchy,
  elementDomId,
  elementTypeOptions,
  filterElements,
} from '@/features/architecture/exploration'
import { elementTypeLabel } from '@/features/architecture/presentation'
import type { ElementReport, RelationshipReport } from '@/types/api'

const props = defineProps<{
  elements: ElementReport[]
  relationships: RelationshipReport[]
  selectedId: string | null
}>()

const emit = defineEmits<{
  select: [id: string]
  close: []
}>()

const headingId = `elements-heading-${useId()}`
const searchId = `element-search-${useId()}`
const searchHelpId = `element-search-help-${useId()}`
const typeFilterId = `element-type-${useId()}`

const query = ref('')
const selectedType = ref(ALL_ELEMENT_TYPES)
const searchInput = ref<HTMLInputElement | null>(null)
const detailHeading = ref<HTMLElement | null>(null)

const byId = computed(() => new Map(props.elements.map((element) => [element.id, element])))
const typeOptions = computed(() => elementTypeOptions(props.elements))
const hasFilters = computed(
  () => query.value.trim() !== '' || selectedType.value !== ALL_ELEMENT_TYPES,
)
const filtered = computed(() => filterElements(props.elements, query.value, selectedType.value))
const hierarchy = computed(() => buildElementHierarchy(props.elements))

const selectedElement = computed(() =>
  props.selectedId === null ? null : (byId.value.get(props.selectedId) ?? null),
)
const selectedParent = computed(() => {
  const parentId = selectedElement.value?.parent_id
  return parentId === null || parentId === undefined ? null : (byId.value.get(parentId) ?? null)
})
const parentLabel = computed(() => {
  const parentId = selectedElement.value?.parent_id
  if (parentId === null || parentId === undefined) {
    return 'Aucun parent'
  }
  return selectedParent.value?.name ?? `Parent inconnu (${parentId})`
})

const incoming = computed(() =>
  props.selectedId === null
    ? []
    : props.relationships.filter(
        (relationship) => relationship.destination_id === props.selectedId,
      ),
)
const outgoing = computed(() =>
  props.selectedId === null
    ? []
    : props.relationships.filter((relationship) => relationship.source_id === props.selectedId),
)

const resultLabel = computed(() => {
  const count = hasFilters.value ? filtered.value.length : props.elements.length
  return `${count} élément${count > 1 ? 's' : ''} affiché${count > 1 ? 's' : ''}`
})

watch(
  () => props.selectedId,
  async (id) => {
    if (id !== null) {
      await nextTick()
      detailHeading.value?.focus()
    }
  },
  { immediate: true },
)

function selectElement(id: string): void {
  emit('select', id)
}

function endpointName(id: string | null): string {
  if (id === null) {
    return 'Non renseigné'
  }
  return byId.value.get(id)?.name ?? `${id} (élément non chargé)`
}

function endpointExists(id: string): boolean {
  return byId.value.has(id)
}

function closeDetail(): void {
  const id = props.selectedId
  emit('close')
  void nextTick(() => {
    if (id !== null) {
      const target = document.getElementById(elementDomId(id))
      if (target !== null) {
        target.focus()
        return
      }
    }
    searchInput.value?.focus()
  })
}

function resetFilters(): void {
  query.value = ''
  selectedType.value = ALL_ELEMENT_TYPES
  void nextTick(() => searchInput.value?.focus())
}
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <h2 :id="headingId" class="text-base font-semibold text-ink">Éléments C4</h2>
    <p class="mt-1 text-sm text-muted">
      Hiérarchie construite à partir des parent_id retournés par le backend.
    </p>

    <div class="mt-4 grid gap-3 sm:grid-cols-[1fr_15rem]">
      <div>
        <label :for="searchId" class="block text-sm font-medium text-ink">
          Rechercher un élément
        </label>
        <input
          :id="searchId"
          ref="searchInput"
          v-model="query"
          type="search"
          autocomplete="off"
          spellcheck="false"
          placeholder="Nom, identifiant ou description"
          class="mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted/70"
          :aria-describedby="searchHelpId"
        />
        <p :id="searchHelpId" class="mt-1 text-xs text-muted">Nom, identifiant ou description.</p>
      </div>
      <div>
        <label :for="typeFilterId" class="block text-sm font-medium text-ink">Type C4</label>
        <select
          :id="typeFilterId"
          v-model="selectedType"
          class="mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink"
        >
          <option v-for="option in typeOptions" :key="option.value" :value="option.value">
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

    <p
      v-if="selectedId !== null && selectedElement === null"
      class="mt-3 rounded-md border border-warning/30 bg-warning-surface p-3 text-sm text-warning"
    >
      L'élément référencé ({{ selectedId }}) est introuvable dans l'architecture chargée.
    </p>

    <div class="mt-4 grid gap-4" :class="selectedElement ? 'lg:grid-cols-2' : ''">
      <div>
        <p v-if="elements.length === 0" class="text-sm text-muted">Aucun élément déclaré.</p>

        <template v-else-if="hasFilters">
          <p v-if="filtered.length === 0" class="text-sm text-muted">
            Aucun élément ne correspond à la recherche.
          </p>
          <ul v-else class="space-y-1">
            <li v-for="element in filtered" :key="element.id">
              <button
                :id="elementDomId(element.id)"
                type="button"
                class="w-full rounded-md border px-2 py-1.5 text-left"
                :class="
                  selectedId === element.id
                    ? 'border-primary/40 bg-primary/10 text-primary'
                    : 'border-transparent text-ink hover:bg-neutral-surface'
                "
                :aria-pressed="selectedId === element.id"
                @click="selectElement(element.id)"
              >
                <span class="block text-sm font-medium">{{ element.name }}</span>
                <span class="mt-0.5 block text-xs text-muted">
                  {{ elementTypeLabel(element.type) }}
                  <span v-if="element.parent_id">
                    · Parent : {{ endpointName(element.parent_id) }}
                  </span>
                </span>
              </button>
            </li>
          </ul>
        </template>

        <ul v-else class="space-y-1">
          <ElementTreeItem
            v-for="root in hierarchy.roots"
            :key="root.id"
            :element="root"
            :children-by-parent="hierarchy.childrenByParent"
            :selected-id="selectedId"
            :depth="0"
            @select="selectElement"
          />
        </ul>
      </div>

      <div v-if="selectedElement" class="rounded-md border border-border bg-canvas p-4">
        <div class="flex flex-wrap items-start justify-between gap-2">
          <h3 ref="detailHeading" tabindex="-1" class="text-base font-semibold text-ink">
            Détail de l'élément
          </h3>
          <button
            type="button"
            class="rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-ink hover:bg-neutral-surface"
            @click="closeDetail"
          >
            Fermer le détail
          </button>
        </div>

        <p class="mt-2 text-lg font-semibold text-ink">{{ selectedElement.name }}</p>

        <dl class="mt-3 grid gap-2 text-sm">
          <div>
            <dt class="text-muted">Identifiant</dt>
            <dd class="break-all font-mono text-xs text-ink">{{ selectedElement.id }}</dd>
          </div>
          <div v-if="selectedElement.architecture_id">
            <dt class="text-muted">Identifiant stable</dt>
            <dd class="break-all font-mono text-xs text-ink">
              {{ selectedElement.architecture_id }}
            </dd>
          </div>
          <div>
            <dt class="text-muted">Type</dt>
            <dd class="text-ink">{{ elementTypeLabel(selectedElement.type) }}</dd>
          </div>
          <div>
            <dt class="text-muted">Description</dt>
            <dd class="text-ink">{{ selectedElement.description || 'Non renseignée' }}</dd>
          </div>
          <div>
            <dt class="text-muted">Technologie</dt>
            <dd class="text-ink">{{ selectedElement.technology || 'Non renseignée' }}</dd>
          </div>
          <div>
            <dt class="text-muted">Parent</dt>
            <dd class="text-ink">{{ parentLabel }}</dd>
          </div>
        </dl>

        <div class="mt-4">
          <h4 class="text-sm font-semibold text-ink">Relations entrantes</h4>
          <p v-if="incoming.length === 0" class="mt-1 text-sm text-muted">
            Aucune relation entrante.
          </p>
          <ul v-else class="mt-2 space-y-2">
            <li
              v-for="relation in incoming"
              :key="relation.id"
              class="rounded-md border border-border bg-surface p-2 text-sm"
            >
              <p class="text-ink">
                <span class="font-semibold">{{ endpointName(relation.source_id) }}</span>
                → cet élément
              </p>
              <p v-if="relation.description" class="mt-0.5 text-muted">
                {{ relation.description }}
              </p>
              <p v-if="relation.technology" class="mt-0.5 text-xs text-muted">
                Technologie : {{ relation.technology }}
              </p>
              <button
                v-if="endpointExists(relation.source_id)"
                type="button"
                class="mt-1 text-xs font-semibold text-primary hover:underline"
                @click="selectElement(relation.source_id)"
              >
                Voir {{ endpointName(relation.source_id) }}
              </button>
            </li>
          </ul>
        </div>

        <div class="mt-4">
          <h4 class="text-sm font-semibold text-ink">Relations sortantes</h4>
          <p v-if="outgoing.length === 0" class="mt-1 text-sm text-muted">
            Aucune relation sortante.
          </p>
          <ul v-else class="mt-2 space-y-2">
            <li
              v-for="relation in outgoing"
              :key="relation.id"
              class="rounded-md border border-border bg-surface p-2 text-sm"
            >
              <p class="text-ink">
                cet élément →
                <span class="font-semibold">{{ endpointName(relation.destination_id) }}</span>
              </p>
              <p v-if="relation.description" class="mt-0.5 text-muted">
                {{ relation.description }}
              </p>
              <p v-if="relation.technology" class="mt-0.5 text-xs text-muted">
                Technologie : {{ relation.technology }}
              </p>
              <button
                v-if="endpointExists(relation.destination_id)"
                type="button"
                class="mt-1 text-xs font-semibold text-primary hover:underline"
                @click="selectElement(relation.destination_id)"
              >
                Voir {{ endpointName(relation.destination_id) }}
              </button>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </section>
</template>
