<script setup lang="ts">
import Button from 'primevue/button'
import ToggleSwitch from 'primevue/toggleswitch'
import { useEditorStore } from '@/stores/editorStore'
import { usePlayerStore } from '@/stores/playerStore'
import TextCardFields from './TextCardFields.vue'

const editor = useEditorStore()
const player = usePlayerStore()

function replayIntro(): void {
  player.seek(editor.trim.start)
  player.play()
}

function replayEndScreen(): void {
  const endScreen = editor.project!.end_screen
  player.seek(Math.max(editor.trim.end - endScreen.duration_seconds - 0.5, editor.trim.start))
  player.play()
}
</script>

<template>
  <div v-if="editor.project">
    <section>
      <div class="field-row">
        <h3>Texte d'intro</h3>
        <ToggleSwitch
          :model-value="editor.project.intro_text.enabled"
          aria-label="Afficher le texte d'intro"
          @update:model-value="editor.updateIntroText({ enabled: $event })"
        />
      </div>
      <p class="muted small">Un titre au début de la vidéo, qui s'efface au bout de quelques secondes.</p>
      <div v-if="editor.project.intro_text.enabled">
        <TextCardFields id-prefix="intro" :card="editor.project.intro_text" @update="editor.updateIntroText($event)" />
        <Button label="Revoir l'intro" icon="pi pi-replay" text size="small" @click="replayIntro" />
      </div>
    </section>

    <section>
      <div class="field-row">
        <h3>Texte de fin</h3>
        <ToggleSwitch
          :model-value="editor.project.end_screen.enabled"
          aria-label="Afficher le texte de fin"
          @update:model-value="editor.updateEndScreen({ enabled: $event })"
        />
      </div>
      <p class="muted small">Un message sur les dernières secondes, pour inviter à venir sur ton live.</p>
      <div v-if="editor.project.end_screen.enabled">
        <TextCardFields id-prefix="end" :card="editor.project.end_screen" @update="editor.updateEndScreen($event)" />
        <Button label="Revoir la fin" icon="pi pi-replay" text size="small" @click="replayEndScreen" />
      </div>
    </section>
  </div>
</template>

<style scoped>
section + section {
  margin-top: 1.5rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border-subtle);
}

h3 {
  margin: 0;
}

.small {
  font-size: 0.8rem;
}
</style>
