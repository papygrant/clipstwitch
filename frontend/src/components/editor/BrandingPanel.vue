<script setup lang="ts">
import { computed } from 'vue'
import InputText from 'primevue/inputtext'
import ToggleSwitch from 'primevue/toggleswitch'
import ColorPicker from 'primevue/colorpicker'
import Button from 'primevue/button'
import type { BrandingStyle } from '@/domain/types'
import { useEditorStore } from '@/stores/editorStore'

const editor = useEditorStore()
const branding = computed(() => editor.project!.branding)

const TWITCH_COLORS: Partial<BrandingStyle> = {
  background_color: '#9146FF',
  text_color: '#FFFFFF',
  border_color: '#0E0E10',
}
const COLOR_FIELDS: { field: 'background_color' | 'text_color' | 'border_color'; label: string }[] = [
  { field: 'background_color', label: 'Fond' },
  { field: 'text_color', label: 'Texte et logo' },
  { field: 'border_color', label: 'Contours' },
]
/** ColorPicker works with hex without "#"; the project stores "#RRGGBB". */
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
    <div v-for="color in COLOR_FIELDS" :key="color.field" class="field-row">
      <label>{{ color.label }}</label>
      <ColorPicker
        :model-value="branding[color.field].slice(1)"
        @update:model-value="editor.updateBranding({ [color.field]: withHash($event as string) })"
      />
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
