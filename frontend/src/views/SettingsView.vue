<script setup lang="ts">
import { onMounted, ref } from 'vue'
import Button from 'primevue/button'
import InputText from 'primevue/inputtext'
import Message from 'primevue/message'
import { useToast } from 'primevue/usetoast'
import { preferencesApi } from '@/api/preferencesApi'
import type { StoragePreferences } from '@/domain/types'

const toast = useToast()
const preferences = ref<StoragePreferences | null>(null)
const isSaving = ref(false)
const saveError = ref<string | null>(null)

async function save(): Promise<void> {
  if (!preferences.value) return
  isSaving.value = true
  saveError.value = null
  try {
    preferences.value = await preferencesApi.update(preferences.value)
    toast.add({ severity: 'success', summary: 'Dossiers enregistrés', life: 3000 })
  } catch (error) {
    saveError.value = error instanceof Error ? error.message : String(error)
  } finally {
    isSaving.value = false
  }
}

onMounted(async () => {
  preferences.value = await preferencesApi.get()
})
</script>

<template>
  <section v-if="preferences" class="settings-view panel">
    <h2>Dossiers import/export</h2>
    <h3>Dossiers d'enregistrement</h3>
    <p class="muted">
      Colle le chemin complet d'un dossier (dans l'Explorateur Windows : clic droit sur le dossier →
      « Copier en tant que chemin d'accès »). Il est créé s'il n'existe pas.
    </p>
    <form @submit.prevent="save">
      <div class="field">
        <label for="sources-dir">Clips horizontaux (vidéos importées)</label>
        <InputText id="sources-dir" v-model="preferences.sources_dir" fluid />
      </div>
      <div class="field">
        <label for="exports-dir">Vidéos verticales (exports)</label>
        <InputText id="exports-dir" v-model="preferences.exports_dir" fluid />
      </div>
      <Message v-if="saveError" severity="error" size="small" class="error">{{ saveError }}</Message>
      <Button type="submit" label="Enregistrer" icon="pi pi-check" :loading="isSaving" />
    </form>
    <p class="muted small">Les nouveaux dossiers s'appliquent aux prochains imports et exports.</p>
  </section>
</template>

<style scoped>
.settings-view {
  max-width: 760px;
  margin: 0 auto;
}

.error {
  margin-bottom: 1rem;
}

.small {
  font-size: 0.8rem;
  margin-top: 1rem;
}
</style>
