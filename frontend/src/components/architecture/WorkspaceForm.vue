<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue'

import InlineHelp from '@/components/common/InlineHelp.vue'
import LoadingState from '@/components/common/LoadingState.vue'
import ProblemAlert from '@/components/common/ProblemAlert.vue'
import type { LoadProblem } from '@/features/architecture/errors'
import {
  ERROR_EXAMPLE,
  NOMINAL_EXAMPLES,
  type WorkspaceExample,
} from '@/features/architecture/workspaceExamples'

const props = defineProps<{
  initialPath: string
  loading: boolean
  problem: LoadProblem | null
  errorId: string
}>()

const emit = defineEmits<{
  load: [path: string]
}>()

const headingId = `workspace-form-heading-${useId()}`
const fieldId = `workspace-path-${useId()}`
const helpId = `workspace-help-${useId()}`

const path = ref(props.initialPath)

watch(
  () => props.initialPath,
  (value) => {
    if (!props.loading) {
      path.value = value
    }
  },
)

const canSubmit = computed(() => path.value.trim().length > 0 && !props.loading)
const describedBy = computed(() => (props.problem ? `${helpId} ${props.errorId}` : helpId))

function selectExample(example: WorkspaceExample): void {
  path.value = example.path
}

function submit(): void {
  if (canSubmit.value) {
    emit('load', path.value.trim())
  }
}
</script>

<template>
  <form
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
    :aria-busy="loading"
    @submit.prevent="submit"
  >
    <h2 :id="headingId" class="text-base font-semibold text-ink">Charger une architecture</h2>
    <p class="mt-1 text-sm text-muted">
      Le chargement valide le DSL et mappe le modèle C4. Il n'est jamais déclenché automatiquement.
    </p>

    <div class="mt-4">
      <label :for="fieldId" class="block text-sm font-medium text-ink">
        Chemin du workspace DSL
      </label>
      <input
        :id="fieldId"
        v-model="path"
        type="text"
        name="workspace-path"
        autocomplete="off"
        autocapitalize="none"
        spellcheck="false"
        placeholder="examples/interventions-compliant.dsl"
        class="mt-1 w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted/70"
        :disabled="loading"
        :aria-invalid="problem ? 'true' : undefined"
        :aria-describedby="describedBy"
      />
      <InlineHelp :help-id="helpId">
        Chemin relatif à la racine <code>architecture/</code>. Exemple :
        <code>examples/interventions-compliant.dsl</code>.
      </InlineHelp>
    </div>

    <ProblemAlert
      v-if="problem"
      :id="errorId"
      class="mt-3"
      :title="problem.title"
      :detail="problem.detail"
      :code="problem.code"
    />

    <fieldset class="mt-4" :disabled="loading">
      <legend class="text-sm font-medium text-ink">Exemples disponibles</legend>
      <p class="mt-1 text-xs text-muted">
        Sélectionnez un exemple pour remplir le chemin. Le chargement reste explicite.
      </p>
      <ul class="mt-2 grid gap-2 sm:grid-cols-2">
        <li v-for="example in NOMINAL_EXAMPLES" :key="example.path">
          <button
            type="button"
            class="w-full rounded-md border p-3 text-left hover:bg-primary/5"
            :class="
              path === example.path ? 'border-primary/50 bg-primary/5' : 'border-border bg-surface'
            "
            @click="selectExample(example)"
          >
            <span class="block text-sm font-semibold text-ink">{{ example.label }}</span>
            <span class="mt-1 block break-all font-mono text-xs text-muted">{{
              example.path
            }}</span>
          </button>
        </li>
      </ul>

      <details class="mt-3 rounded-md border border-border p-3">
        <summary class="cursor-pointer text-sm font-medium text-ink">
          Tester la gestion d'erreur
        </summary>
        <p class="mt-2 text-sm text-muted">
          Cet exemple provoque volontairement une erreur de validation DSL.
        </p>
        <button
          type="button"
          class="mt-2 inline-flex items-center rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-primary hover:bg-primary/5"
          @click="selectExample(ERROR_EXAMPLE)"
        >
          {{ ERROR_EXAMPLE.label }}
          <span class="ml-2 font-mono text-xs font-normal text-muted">{{
            ERROR_EXAMPLE.path
          }}</span>
        </button>
      </details>
    </fieldset>

    <div class="mt-4 flex flex-wrap items-center gap-3">
      <button
        type="submit"
        class="inline-flex rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="!canSubmit"
      >
        {{ loading ? 'Chargement…' : "Charger l'architecture" }}
      </button>
      <p class="text-xs text-muted">Aucune évaluation M3 n'est lancée après le chargement.</p>
    </div>

    <LoadingState v-if="loading" class="mt-3" label="Chargement de l'architecture en cours…" />
  </form>
</template>
