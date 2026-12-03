<script setup lang="ts">
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
</script>

<template>
  <div class="space-y-6">
    <PageHeader
      title="Analyse M4"
      description="Analyse qualitative consultative des risques et recommandations."
    />
    <EmptyState
      title="Socle prêt"
      description="L'analyse qualitative sera implémentée à l'étape suivante."
    />
  </div>
</template>
