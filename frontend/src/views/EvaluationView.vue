<script setup lang="ts">
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
</script>

<template>
  <div class="space-y-6">
    <PageHeader
      title="Évaluation M3"
      description="Exécutez les règles déterministes et consultez le Quality Gate."
    />
    <EmptyState
      title="Socle prêt"
      description="L'évaluation déterministe sera implémentée à l'étape suivante."
    />
  </div>
</template>
