<script setup lang="ts">
import { RouterLink } from 'vue-router'

import PageHeader from '@/components/common/PageHeader.vue'
</script>

<template>
  <div class="space-y-6">
    <PageHeader
      title="Page introuvable"
      description="La page demandée n'existe pas ou a été déplacée."
    />
    <RouterLink
      to="/"
      class="inline-flex rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong"
    >
      Retour au tableau de bord
    </RouterLink>
  </div>
</template>
