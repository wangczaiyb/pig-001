<script setup lang="ts">
import { Search } from '@element-plus/icons-vue'
const model = defineModel<string>({ default: '' })
withDefaults(defineProps<{ placeholder?: string; buttonText?: string }>(), { placeholder: 'Enter a keyword', buttonText: 'Search Database' })
const emit = defineEmits<{ search: [value: string] }>()
</script>
<template>
  <div class="search-bar">
    <el-input v-model="model" :placeholder="placeholder" :prefix-icon="Search" clearable size="large" @keyup.enter="emit('search', model)" />
    <el-button type="primary" size="large" @click="emit('search', model)">{{ buttonText }}</el-button>
  </div>
</template>
<style scoped>
.search-bar { display:flex;width:100%;gap:0; }
.search-bar :deep(.el-input__wrapper) { min-height:44px;border-radius:8px 0 0 8px;padding-left:16px; }
.search-bar .el-button { min-width:126px;border-radius:0 8px 8px 0; }
@media(max-width:560px){.search-bar{gap:8px;flex-direction:column}.search-bar :deep(.el-input__wrapper),.search-bar .el-button{width:100%;border-radius:8px}}
</style>
