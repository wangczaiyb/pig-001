<script setup lang="ts">
withDefaults(defineProps<{ chromosome?: string; start?: number; end?: number; label?: string }>(), { chromosome: 'chr2', start: 1484000, end: 1528000, label: 'PERE000001' })
</script>
<template>
  <div class="track" aria-label="Simplified genomic locus diagram">
    <div class="axis"><span>{{ chromosome }}:{{ start.toLocaleString() }}</span><span>{{ end.toLocaleString() }}</span></div>
    <div class="line"><i v-for="n in 9" :key="n" :style="{left: `${(n-1)*12.5}%`}" /></div>
    <div class="enhancer"><span>{{ label }}</span></div>
    <div class="gene gene-a"><b>IGF2</b><span>›››››</span></div>
    <div class="gene gene-b"><b>H19</b><span>‹‹‹‹‹</span></div>
    <div class="legend"><i /> Candidate enhancer <em /> Gene / transcript</div>
  </div>
</template>
<style scoped>
.track { position: relative; height: 146px; padding-top: 26px; overflow: hidden; background: repeating-linear-gradient(90deg,#fff 0,#fff 49px,#f7f8f8 50px); }
.axis { position:absolute;top:0;left:0;right:0;display:flex;justify-content:space-between;color:#7e878c;font:10px ui-monospace,monospace}.line{position:absolute;left:2%;right:2%;top:43px;height:1px;background:#aeb5b8}.line i{position:absolute;top:-4px;width:1px;height:9px;background:#aeb5b8}.enhancer{position:absolute;left:28%;top:35px;width:15%;height:17px;background:#263f3a;color:#fff;text-align:center;font:9px/17px ui-monospace,monospace}.gene{position:absolute;height:22px;border-top:3px solid #687277;color:#465056;font-size:10px}.gene span{letter-spacing:2px}.gene-a{left:48%;top:72px;width:30%}.gene-b{left:13%;top:103px;width:25%;text-align:right}.gene b{margin-right:8px}.legend{position:absolute;right:6px;bottom:0;color:#7b8589;font-size:10px}.legend i,.legend em{display:inline-block;width:12px;height:5px;margin:0 4px;background:#263f3a}.legend em{height:2px;background:#687277}
</style>
