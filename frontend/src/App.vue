<script setup lang="ts">
import Toast from 'primevue/toast'
import ConfirmDialog from 'primevue/confirmdialog'
</script>

<template>
  <header class="app-header">
    <RouterLink to="/" class="brand">
      <i class="pi pi-video" />
      <span>Clips<strong>Twitch</strong></span>
    </RouterLink>
    <span class="muted tagline">Clips horizontaux → vidéos verticales</span>
    <span class="spacer" />
    <!-- Pages add their own actions here (the editor: Modèles, Export). -->
    <div id="header-actions" class="header-actions" />
    <RouterLink :to="{ name: 'settings' }" class="settings-link">
      <i class="pi pi-folder-open" /> Dossiers import/export
    </RouterLink>
  </header>
  <main class="app-main">
    <RouterView />
  </main>
  <Toast position="bottom-right" />
  <ConfirmDialog />
</template>

<style scoped>
.app-header {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.75rem 1.5rem;
  border-bottom: 1px solid var(--border-subtle);
  background: var(--surface-panel);
}

.brand {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: inherit;
  text-decoration: none;
  font-size: 1.2rem;
  font-weight: 800;
}

.brand .pi,
.brand strong {
  color: var(--twitch-purple);
}

.spacer {
  flex: 1;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.settings-link {
  color: var(--text-muted);
  text-decoration: none;
}

.settings-link:hover {
  color: #fff;
}

.tagline {
  font-size: 0.9rem;
}

.app-main {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 1rem 1.5rem;
}
</style>
