<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { useId } from 'vue'

interface ExampleWorkspace {
  label: string
  path: string
}

const NOMINAL_EXAMPLES: ExampleWorkspace[] = [
  { label: 'Workspace de référence', path: 'workspace.dsl' },
  { label: 'Conforme', path: 'examples/interventions-compliant.dsl' },
  { label: 'Non conforme', path: 'examples/interventions-non-compliant.dsl' },
  { label: 'Incomplète', path: 'examples/interventions-incomplete.dsl' },
  { label: 'Minimale', path: 'examples/interventions-minimal.dsl' },
]

const ERROR_EXAMPLE: ExampleWorkspace = {
  label: 'DSL invalide',
  path: 'examples/invalid.dsl',
}

const headingId = useId()
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <h2 :id="headingId" class="text-base font-semibold text-ink">Démarrer une démonstration</h2>
    <p class="mt-1 text-sm text-muted">
      Choisissez un exemple réel. Le chargement se fait ensuite depuis la page Architecture.
    </p>
    <ul class="mt-4 grid gap-2 sm:grid-cols-2">
      <li v-for="example in NOMINAL_EXAMPLES" :key="example.path">
        <RouterLink
          :to="{ path: '/architecture', query: { workspace: example.path } }"
          class="block rounded-md border border-border p-3 hover:border-primary/40 hover:bg-primary/5"
        >
          <span class="block text-sm font-semibold text-ink">{{ example.label }}</span>
          <span class="mt-1 block break-all font-mono text-xs text-muted">{{ example.path }}</span>
        </RouterLink>
      </li>
    </ul>

    <details class="mt-4 rounded-md border border-border p-3">
      <summary class="cursor-pointer text-sm font-medium text-ink">
        Tester la gestion d'erreur
      </summary>
      <p class="mt-2 text-sm text-muted">
        Cet exemple provoque volontairement une erreur de validation DSL.
      </p>
      <RouterLink
        :to="{ path: '/architecture', query: { workspace: ERROR_EXAMPLE.path } }"
        class="mt-2 inline-flex items-center rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-primary hover:bg-primary/5"
      >
        {{ ERROR_EXAMPLE.label }}
        <span class="ml-2 font-mono text-xs font-normal text-muted">{{ ERROR_EXAMPLE.path }}</span>
      </RouterLink>
    </details>
  </section>
</template>
