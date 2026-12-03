<script setup lang="ts">
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
</script>

<template>
  <div class="space-y-6">
    <PageHeader
      title="Architecture"
      description="Chargez un workspace Structurizr DSL et explorez son modèle C4."
    />
    <EmptyState
      title="Socle prêt"
      description="Le chargement et l'exploration de l'architecture seront implémentés à l'étape suivante."
    />
  </div>
</template>
