<script setup lang="ts" generic="Preset extends { label: string }">
/** Ready-made settings in one click: the preset matching the current settings is highlighted. */
const props = defineProps<{ presets: readonly Preset[]; isSelected: (preset: Preset) => boolean }>()
const emit = defineEmits<{ pick: [preset: Preset] }>()
</script>

<template>
  <div class="presets">
    <button
      v-for="preset in props.presets"
      :key="preset.label"
      type="button"
      class="preset"
      :class="{ selected: props.isSelected(preset) }"
      @click="emit('pick', preset)"
    >
      {{ preset.label }}
    </button>
  </div>
</template>

<style scoped>
.presets {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-bottom: 0.9rem;
}

.preset {
  padding: 0.3rem 0.6rem;
  border: 1px solid var(--border-subtle);
  border-radius: 6px;
  background: var(--surface-raised);
  color: inherit;
  font: inherit;
  font-size: 0.8rem;
  cursor: pointer;
}

.preset.selected {
  border-color: var(--twitch-purple);
}
</style>
