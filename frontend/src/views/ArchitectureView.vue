<script setup lang="ts">
import { computed, onBeforeUnmount, useId } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import ArchitectureExplorer from '@/components/architecture/ArchitectureExplorer.vue'
import ArchitectureOverview from '@/components/architecture/ArchitectureOverview.vue'
import WorkspaceForm from '@/components/architecture/WorkspaceForm.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
import { useWorkspaceLoader } from '@/composables/useWorkspaceLoader'
import { useSessionStore } from '@/stores/session'

const route = useRoute()
const session = useSessionStore()
const { loading, problem, load, cancel } = useWorkspaceLoader()
const formErrorId = `workspace-load-error-${useId()}`

const queryPath = computed(() =>
  typeof route.query.workspace === 'string' ? route.query.workspace : '',
)
const requestedElementId = computed(() =>
  typeof route.query.element === 'string' ? route.query.element : null,
)
const initialPath = computed(() => queryPath.value || session.workspacePath || '')

async function handleLoad(path: string): Promise<void> {
  await load(path)
}

onBeforeUnmount(cancel)
</script>

<template>
  <div class="space-y-6">
    <PageHeader
      title="Architecture"
      description="Chargez un workspace Structurizr DSL et consultez son modèle C4."
    />

    <nav aria-label="Actions de l'architecture" class="flex flex-wrap gap-2">
      <RouterLink
        to="/"
        class="inline-flex items-center rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-ink hover:bg-neutral-surface"
      >
        Tableau de bord
      </RouterLink>
      <RouterLink
        to="/architecture"
        class="inline-flex items-center rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-ink hover:bg-neutral-surface"
        exact-active-class="border-primary/40 bg-primary/5 text-primary"
      >
        Exploration de l'architecture
      </RouterLink>
      <RouterLink
        to="/evaluation"
        class="inline-flex items-center rounded-md border border-primary/30 px-3 py-1.5 text-sm font-semibold text-primary hover:bg-primary/5"
      >
        Lancer l'évaluation M3
      </RouterLink>
    </nav>

    <WorkspaceForm
      :initial-path="initialPath"
      :loading="loading"
      :problem="problem"
      :error-id="formErrorId"
      @load="handleLoad"
    />

    <p v-if="problem && session.architecture" class="text-sm text-muted">
      La dernière architecture chargée reste disponible ci-dessous.
    </p>

    <template v-if="session.architecture">
      <ArchitectureOverview
        :architecture="session.architecture.architecture"
        :structurizr-version="session.architecture.structurizr_version"
        :diagnostics="session.architecture.mapping_diagnostics"
      />

      <ArchitectureExplorer
        :key="session.architecture.generated_at"
        :elements="session.architecture.architecture.elements"
        :relationships="session.architecture.architecture.relationships"
        :initial-selected-id="requestedElementId"
      />
    </template>

    <EmptyState
      v-else-if="!loading"
      title="Aucune architecture chargée"
      description="Sélectionnez un exemple ou saisissez un chemin, puis lancez le chargement."
    />
  </div>
</template>
