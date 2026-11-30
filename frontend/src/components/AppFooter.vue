<template>
  <footer>
    <div class="footer-accent" />
    <div class="footer-inner">
      <div class="footer-brand">
        <span class="seal">NEAU<small>1948</small></span>
        <div>
          <strong>Pig Enhancer Regulatory Database</strong>
          <p>Northeast Agricultural University Research Data Platform</p>
        </div>
      </div>
      <div class="footer-links">
        <router-link to="/enhancers">Search</router-link>
        <router-link to="/genome-browser">Genome Browser</router-link>
        <router-link to="/downloads">Downloads</router-link>
        <router-link to="/help">Documentation</router-link>
      </div>
      <div class="footer-status">
        <span><i /> MySQL LIVE</span>
        <small>Sscrofa11.1 · Versioned records</small>
      </div>
    </div>
    <div class="footer-bottom">
      <span>Integrated data services for porcine regulatory genomics and multi-omics research</span>
      <span>Diligence · Integrity · Dedication · Innovation</span>
    </div>
  </footer>
</template>

<style scoped>
footer { position: relative; color: #b9cec3; background: #052f23; }
.footer-accent { height: 3px; background: linear-gradient(90deg,#c8a45a 0 16%,#0b6b43 16% 100%); }
.footer-inner { width: min(1440px,calc(100% - 48px)); min-height: 126px; margin: auto; display: grid; grid-template-columns: 1.4fr auto auto; gap: 46px; align-items: center; }
.footer-brand { display: flex; align-items: center; gap: 13px; }
.seal { width: 45px; height: 45px; display: grid; place-content: center; border: 1px solid rgba(215,185,103,.6); border-radius: 50%; color: #f4ecd6; font: 700 9px Georgia,serif; letter-spacing: .05em; text-align: center; }
.seal small { display: block; margin-top: 3px; color: #c8a45a; font-size: 6px; letter-spacing: .1em; }
strong { color: #fff; font: 700 16px "Noto Serif SC","Songti SC",serif; letter-spacing: .05em; }
p { margin: 7px 0 0; color: #819f90; font-size: 10px; letter-spacing: .03em; }
.footer-links { display: flex; gap: 22px; font-size: 12px; }
.footer-links a { position: relative; color: #a9c1b5; }
.footer-links a:hover { color: #e7d7ab; }
.footer-status { padding-left: 24px; border-left: 1px solid rgba(255,255,255,.13); }
.footer-status span,.footer-status small { display: block; }
.footer-status span { color: #e4eee9; font: 700 10px ui-monospace,monospace; letter-spacing: .08em; }
.footer-status i { display: inline-block; width: 6px; height: 6px; margin-right: 6px; border-radius: 50%; background: #67c393; box-shadow: 0 0 0 3px rgba(103,195,147,.12); }
.footer-status small { margin-top: 8px; color: #789789; font-size: 9px; }
.footer-bottom { min-height: 42px; padding: 0 max(24px,calc((100% - 1440px)/2)); display: flex; justify-content: space-between; align-items: center; color: #6f8e80; border-top: 1px solid rgba(255,255,255,.08); font-size: 10px; }
@media(max-width:900px){
  .footer-inner { width: calc(100% - 28px); padding: 28px 0; grid-template-columns: 1fr; gap: 24px; }
  .footer-links { flex-wrap: wrap; }
  .footer-status { padding: 0; border: 0; }
  .footer-bottom { padding: 12px 14px; align-items: flex-start; flex-direction: column; gap: 7px; }
}
</style>
