<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { useId } from 'vue'

import type { JourneyStatus, JourneyStep } from '@/features/dashboard/journey'

defineProps<{
  steps: JourneyStep[]
}>()

const headingId = useId()

const STATUS_META: Record<JourneyStatus, { label: string; className: string }> = {
  'not-started': {
    label: 'À démarrer',
    className: 'border-neutral/30 bg-neutral-surface text-neutral',
  },
  completed: {
    label: 'Terminé',
    className: 'border-success/30 bg-success-surface text-success',
  },
  attention: {
    label: 'À relancer',
    className: 'border-warning/30 bg-warning-surface text-warning',
  },
}
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <h2 :id="headingId" class="text-base font-semibold text-ink">Parcours d'analyse</h2>
    <ol class="mt-4 space-y-3">
      <li
        v-for="(step, index) in steps"
        :key="step.key"
        class="flex flex-col gap-3 rounded-md border border-border p-3 sm:flex-row sm:items-center sm:justify-between"
      >
        <div class="flex min-w-0 items-start gap-3">
          <span
            class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-border bg-canvas text-sm font-semibold text-muted"
            aria-hidden="true"
          >
            {{ index + 1 }}
          </span>
          <div class="min-w-0">
            <h3 class="font-semibold text-ink">{{ step.title }}</h3>
            <p class="mt-1 text-sm text-muted">{{ step.description }}</p>
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-3 sm:shrink-0">
          <span
            class="inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold"
            :class="STATUS_META[step.status].className"
            :data-status="step.status"
          >
            {{ STATUS_META[step.status].label }}
          </span>
          <RouterLink
            :to="step.to"
            class="inline-flex items-center rounded-md border border-primary/30 px-3 py-1.5 text-sm font-semibold text-primary hover:bg-primary/5"
          >
            {{ step.actionLabel }}
          </RouterLink>
        </div>
      </li>
    </ol>
  </section>
</template>
