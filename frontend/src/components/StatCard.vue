<script setup lang="ts">
defineProps<{ label: string; value: string; note: string; index?: number }>()
</script>
<template>
  <article class="stat-card card">
    <div class="stat-top"><span class="index">0{{ (index ?? 0) + 1 }}</span><i /></div>
    <div><p>{{ label }}</p><strong>{{ value }}</strong><small>{{ note }}</small></div>
  </article>
</template>
<style scoped>
.stat-card { position:relative;min-height:158px;padding:21px;overflow:hidden;border-top:3px solid #0b6b43;transition:transform .2s,box-shadow .2s; }
.stat-card::after{content:"";position:absolute;width:105px;height:105px;right:-64px;bottom:-65px;border:18px solid rgba(11,107,67,.035);border-radius:50%}
.stat-card:hover{transform:translateY(-3px);box-shadow:0 18px 34px rgba(10,65,44,.1)}
.stat-top{display:flex;align-items:center;justify-content:space-between}.stat-top i{width:24px;height:2px;background:#c8a45a}
.stat-card p { margin:15px 0 0;color:#60766b;font-size:12px;font-weight:600; }
.stat-card strong { display:block;margin:8px 0 7px;color:#143a2d;font:700 31px Georgia,"Noto Serif SC",serif;letter-spacing:-.02em; }
.stat-card small { color:#89988f;font-size:10px; }
.index { color:#9aaca1;font:9px ui-monospace,monospace;letter-spacing:.09em; }
</style>
