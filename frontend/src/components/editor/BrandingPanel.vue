<script setup lang="ts">
import { computed } from 'vue'
import InputText from 'primevue/inputtext'
import ToggleSwitch from 'primevue/toggleswitch'
import ColorPicker from 'primevue/colorpicker'
import Button from 'primevue/button'
import { useEditorStore } from '@/stores/editorStore'

const editor = useEditorStore()
const branding = computed(() => editor.project!.branding)

const TWITCH_COLORS = { background_color: '#9146FF', text_color: '#FFFFFF' }
const withHash = (hex: string) => (hex.startsWith('#') ? hex : `#${hex}`)
</script>

<template>
  <div v-if="editor.project">
    <div class="field-row">
      <label>Afficher le bandeau</label>
      <ToggleSwitch :model-value="branding.enabled" @update:model-value="editor.updateBranding({ enabled: $event })" />
    </div>
    <div class="field">
      <label for="channel-name">Nom de la chaîne</label>
      <InputText
        id="channel-name"
        :model-value="branding.channel_name"
        @update:model-value="editor.updateBranding({ channel_name: $event ?? '' })"
      />
    </div>
    <div class="field-row">
      <label>Logo Twitch</label>
      <ToggleSwitch
        :model-value="branding.show_twitch_logo"
        @update:model-value="editor.updateBranding({ show_twitch_logo: $event })"
      />
    </div>
    <div class="field-row">
      <label>Couleur du fond / du texte</label>
      <span class="colors">
        <ColorPicker
          :model-value="branding.background_color.slice(1)"
          @update:model-value="editor.updateBranding({ background_color: withHash($event as string) })"
        />
        <ColorPicker
          :model-value="branding.text_color.slice(1)"
          @update:model-value="editor.updateBranding({ text_color: withHash($event as string) })"
        />
      </span>
    </div>
    <Button
      label="Couleurs Twitch"
      icon="pi pi-refresh"
      severity="secondary"
      size="small"
      @click="editor.updateBranding(TWITCH_COLORS)"
    />
  </div>
</template>

<style scoped>
.colors {
  display: flex;
  gap: 0.5rem;
}
</style>
