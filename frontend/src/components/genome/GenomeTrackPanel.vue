<script setup lang="ts">
import type { IgvTrackConfig } from '../../types/genome'

const props = defineProps<{ tracks: IgvTrackConfig[]; modelValue: string[] }>()
const emit = defineEmits<{
  (event: 'update:modelValue', value: string[]): void
  (event: 'toggle', value: string[]): void
  (event: 'reset'): void
}>()

function change(value: string[]) {
  emit('update:modelValue', value)
  emit('toggle', value)
}

function changeFromElement(value: unknown) {
  change(Array.isArray(value) ? value.map(String) : [])
}

function selectAll() {
  change(props.tracks.map(track => track.key))
}
</script>

<template>
  <aside class="track-panel card">
    <div class="card-header">
      <div><p class="section-label">Track control</p><h2>Track Configuration</h2></div>
      <span>{{ modelValue.length }}/{{ tracks.length }}</span>
    </div>
    <div class="panel-actions">
      <button type="button" @click="selectAll">Show All</button>
      <button type="button" @click="change([])">Hide All</button>
    </div>
    <el-checkbox-group :model-value="modelValue" class="track-list" @change="changeFromElement">
      <el-checkbox v-for="track in tracks" :key="track.key" :value="track.key">
        <span class="track-copy"><strong>{{ track.name }}</strong><small>{{ track.description }}</small></span>
      </el-checkbox>
    </el-checkbox-group>
    <button class="reset-button" type="button" @click="emit('reset')">Restore Default Tracks and Locus</button>
    <p class="panel-note">These lightweight demonstration tracks do not represent validated biological findings.</p>
  </aside>
</template>

<style scoped>
.track-panel { overflow: hidden; box-shadow: none; }
.track-panel .card-header { align-items: end; }
.track-panel .card-header .section-label { margin-bottom: 5px; font-size: 9px; }
.track-panel .card-header span { color: #777; font: 11px ui-monospace, monospace; }
.panel-actions { display: grid; grid-template-columns: 1fr 1fr; border-bottom: 1px solid #e4e6e7; }
.panel-actions button, .reset-button { min-height: 36px; color: #3f484b; background: #f7f7f7; border: 0; cursor: pointer; }
.panel-actions button + button { border-left: 1px solid #e4e6e7; }
.panel-actions button:hover, .reset-button:hover { color: #111; background: #eceeee; }
.track-list { display: grid; padding: 6px 14px; }
.track-list :deep(.el-checkbox) { height: auto; min-height: 52px; margin: 0; border-bottom: 1px solid #eceeef; white-space: normal; }
.track-list :deep(.el-checkbox__label) { width: calc(100% - 24px); }
.track-copy { display: grid; gap: 4px; padding: 9px 0; }
.track-copy strong { color: #222; font-size: 12px; }
.track-copy small { color: #777; font-size: 10px; line-height: 1.4; }
.reset-button { width: calc(100% - 28px); margin: 12px 14px 0; border: 1px solid #cfd3d4; }
.panel-note { margin: 12px 14px 16px; color: #858b8d; font-size: 10px; line-height: 1.6; }
</style>
