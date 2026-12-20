<script setup lang="ts">
import type { FadeEffect } from '@/domain/types'
import ColorField from '../fields/ColorField.vue'

const props = defineProps<{ effect: FadeEffect }>()
const emit = defineEmits<{ change: [changes: Partial<FadeEffect>] }>()
</script>

<template>
  <ColorField label="Couleur du fondu" :model-value="props.effect.color" @update:model-value="emit('change', { color: $event })" />
  <p class="muted small">L'image passe à cette couleur au milieu de l'effet, puis revient.</p>
</template>

<style scoped>
.small {
  font-size: 0.8rem;
}
</style>
