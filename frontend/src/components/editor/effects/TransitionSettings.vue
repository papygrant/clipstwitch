<script setup lang="ts">
import { computed } from 'vue'
import Button from 'primevue/button'
import { TRANSITION_STYLE_LABELS, nearestSceneCut } from '@/domain/effects'
import type { SceneTransitionEffect } from '@/domain/types'
import { useEditorStore } from '@/stores/editorStore'
import ChoiceField from '../fields/ChoiceField.vue'

const props = defineProps<{ effect: SceneTransitionEffect }>()
const emit = defineEmits<{ change: [changes: Partial<SceneTransitionEffect>] }>()
const editor = useEditorStore()

const middle = computed(() => props.effect.start_seconds + props.effect.duration_seconds / 2)
const closestCut = computed(() => nearestSceneCut(editor.project?.scenes ?? [], middle.value))
// Same rule as the export: the cut must be under the effect.
const isOnACut = computed(
  () => closestCut.value !== null && Math.abs(closestCut.value - middle.value) <= props.effect.duration_seconds / 2,
)

function centreOnClosestCut(): void {
  if (closestCut.value === null) return
  emit('change', { start_seconds: Math.max(closestCut.value - props.effect.duration_seconds / 2, 0) })
}
</script>

<template>
  <ChoiceField label="Style" :model-value="props.effect.style" :options="TRANSITION_STYLE_LABELS" @update:model-value="emit('change', { style: $event })" />
  <p v-if="isOnACut" class="muted small">
    <i class="pi pi-check-circle" /> Sur le changement de scène. La scène suivante apparaît à travers la précédente
    (fondu enchaîné) ou la pousse (glissement).
  </p>
  <template v-else>
    <p class="warning small">
      <i class="pi pi-exclamation-triangle" />
      {{ closestCut === null ? "Le clip n'a qu'une scène : cette transition n'a pas d'effet." : "Pas de changement de scène sous cette transition : elle n'a pas d'effet." }}
    </p>
    <Button
      v-if="closestCut !== null"
      label="Caler sur le changement de scène le plus proche"
      icon="pi pi-arrows-h"
      size="small"
      severity="secondary"
      @click="centreOnClosestCut"
    />
  </template>
</template>

<style scoped>
.small {
  font-size: 0.8rem;
}

.warning {
  color: var(--p-orange-400);
}
</style>
