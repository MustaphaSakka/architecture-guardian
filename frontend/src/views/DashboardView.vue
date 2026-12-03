<script setup lang="ts">
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
</script>

<template>
  <div class="space-y-6">
    <PageHeader
      title="Tableau de bord"
      description="Vue d'ensemble de l'architecture chargée et des analyses."
    />
    <EmptyState
      title="Socle prêt"
      description="Le tableau de bord sera implémenté à l'étape suivante."
    />
  </div>
</template>
