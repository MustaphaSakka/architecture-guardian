<script setup lang="ts">
import { computed, onBeforeUnmount, ref, useId, watch } from 'vue'

import LoadingState from '@/components/common/LoadingState.vue'
import ProblemAlert from '@/components/common/ProblemAlert.vue'
import { describeLoadError, type ApiProblem } from '@/features/architecture/errors'
import { analysisExportModeLabel, reportSourceLabel } from '@/features/reporting/presentation'
import { triggerReportDownload } from '@/services/reporting/download'
import {
  fetchReportExport,
  ReportExportError,
  type ReportExport,
  type ReportFormat,
  type ReportKind,
} from '@/services/reporting/reportExport'

const props = defineProps<{
  kind: ReportKind
  workspacePath: string
  analysisEnableAi: boolean | null
  analysisModeKnown: boolean
}>()

const headingId = `report-export-${useId()}`
const formatId = `report-format-${useId()}`
const previewId = `report-preview-${useId()}`

const FORMAT_OPTIONS: { value: ReportFormat; label: string }[] = [
  { value: 'json', label: 'JSON' },
  { value: 'markdown', label: 'Markdown' },
]

const format = ref<ReportFormat>('json')
const loading = ref(false)
const problem = ref<ApiProblem | null>(null)
const report = ref<ReportExport | null>(null)
let controller: AbortController | null = null

const sourceLabel = computed(() => reportSourceLabel(props.kind))
const modeNote = computed(() =>
  props.kind === 'analyze'
    ? analysisExportModeLabel(props.analysisEnableAi, props.analysisModeKnown)
    : null,
)
const generationNote = computed(() => {
  if (props.kind === 'analyze') {
    return 'La génération relance M3 puis M4 côté backend. Une analyse M4 peut varier entre deux appels.'
  }
  if (props.kind === 'evaluate') {
    return "La génération relance l'évaluation M3 côté backend."
  }
  return "La génération relance le chargement de l'architecture côté backend."
})

watch(format, () => {
  report.value = null
  problem.value = null
})

async function fetchReport(): Promise<void> {
  if (loading.value) {
    return
  }

  loading.value = true
  problem.value = null
  report.value = null
  controller = new AbortController()

  try {
    report.value = await fetchReportExport({
      kind: props.kind,
      workspacePath: props.workspacePath,
      format: format.value,
      enableAi: props.kind === 'analyze' ? (props.analysisEnableAi ?? false) : undefined,
      signal: controller.signal,
    })
  } catch (caught) {
    if (caught instanceof DOMException && caught.name === 'AbortError') {
      return
    }
    if (caught instanceof ReportExportError) {
      problem.value = {
        title: 'Réponse inattendue',
        detail: caught.message,
        code: null,
      }
    } else {
      problem.value = describeLoadError(caught, 'La génération du rapport a échoué')
    }
  } finally {
    loading.value = false
    controller = null
  }
}

function download(): void {
  if (report.value) {
    triggerReportDownload(report.value)
  }
}

onBeforeUnmount(() => {
  controller?.abort()
})
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <h2 :id="headingId" class="text-base font-semibold text-ink">Exporter le rapport</h2>
    <p class="mt-1 text-sm text-muted">
      {{ sourceLabel }}
      <span class="ml-1 break-all font-mono text-xs">{{ workspacePath }}</span>
    </p>
    <p class="mt-1 text-xs text-muted">{{ generationNote }}</p>
    <p v-if="modeNote" class="mt-1 text-xs text-muted">{{ modeNote }}</p>

    <div class="mt-3 flex flex-wrap items-end gap-3">
      <div>
        <label :for="formatId" class="block text-sm font-medium text-ink">Format</label>
        <select
          :id="formatId"
          v-model="format"
          class="mt-1 rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink"
        >
          <option v-for="option in FORMAT_OPTIONS" :key="option.value" :value="option.value">
            {{ option.label }}
          </option>
        </select>
      </div>
      <button
        type="button"
        class="inline-flex rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong disabled:cursor-not-allowed disabled:opacity-60"
        :disabled="loading"
        @click="fetchReport"
      >
        {{ loading ? 'Génération…' : 'Récupérer le rapport' }}
      </button>
    </div>

    <LoadingState v-if="loading" class="mt-3" label="Génération du rapport en cours…" />

    <ProblemAlert
      v-if="problem"
      class="mt-3"
      :title="problem.title"
      :detail="problem.detail"
      :code="problem.code"
    />

    <div v-if="report" class="mt-4">
      <h3 :id="previewId" class="text-sm font-semibold text-ink">
        Aperçu {{ report.format === 'json' ? 'JSON' : 'Markdown' }}
      </h3>
      <div
        class="mt-1 max-h-96 overflow-auto rounded-md border border-border bg-canvas p-3"
        tabindex="0"
        role="region"
        :aria-labelledby="previewId"
      >
        <pre class="whitespace-pre-wrap break-words text-xs text-ink">{{ report.text }}</pre>
      </div>
      <p class="mt-1 break-all text-xs text-muted">
        Fichier : <span class="font-mono">{{ report.filename }}</span> · {{ report.mimeType }}
      </p>
      <button
        type="button"
        class="mt-2 inline-flex rounded-md border border-primary/30 px-4 py-2 text-sm font-semibold text-primary hover:bg-primary/5"
        @click="download"
      >
        Télécharger le fichier
      </button>
    </div>
  </section>
</template>
