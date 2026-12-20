<script setup lang="ts">
import Button from 'primevue/button'
import ToggleSwitch from 'primevue/toggleswitch'
import { useEditorStore } from '@/stores/editorStore'
import MediaPicker from './fields/MediaPicker.vue'
import SliderField from './fields/SliderField.vue'

const editor = useEditorStore()
</script>

<template>
  <div v-if="editor.project">
    <div class="field-row">
      <h3>Volume égalisé</h3>
      <ToggleSwitch
        :model-value="editor.project.audio.normalize_loudness"
        aria-label="Égaliser le volume"
        @update:model-value="editor.updateAudio({ normalize_loudness: $event })"
      />
    </div>
    <p class="muted small">
      Toutes tes vidéos sortent au même volume, celui qu'attendent TikTok, Reels et Shorts (−14 LUFS) : ni trop fort, ni
      trop faible.
    </p>

    <h3 class="section-gap">Musique de fond</h3>
    <p class="muted small">Elle tourne en boucle sous tout le clip. Importe tes propres musiques (libres de droits).</p>
    <MediaPicker
      kind="sound"
      :selected-id="editor.project.audio.music_media_id ?? ''"
      @select="editor.updateAudio({ music_media_id: $event.id })"
    />
    <template v-if="editor.project.audio.music_media_id">
      <SliderField
        label="Volume de la musique"
        :model-value="editor.project.audio.music_volume"
        :min="0"
        :max="1"
        :step="0.05"
        :format="(value) => `${Math.round(value * 100)} %`"
        @update:model-value="editor.updateAudio({ music_volume: $event })"
      />
      <div class="field-row">
        <label>Baisser la musique quand tu parles</label>
        <ToggleSwitch
          :model-value="editor.project.audio.duck_music_under_voice"
          aria-label="Baisser la musique quand tu parles"
          @update:model-value="editor.updateAudio({ duck_music_under_voice: $event })"
        />
      </div>
      <p class="muted small">L'aperçu joue la musique ; la baisse sous ta voix s'entend dans la vidéo exportée.</p>
      <Button
        label="Retirer la musique"
        icon="pi pi-times"
        severity="secondary"
        text
        size="small"
        @click="editor.updateAudio({ music_media_id: null })"
      />
    </template>
  </div>
</template>

<style scoped>
h3 {
  margin: 0;
}

.section-gap {
  margin-top: 1.5rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border-subtle);
}

.small {
  font-size: 0.8rem;
}
</style>
