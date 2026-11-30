<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { Lock, User } from '@element-plus/icons-vue'
import { useAuthStore } from '../stores/auth'

const route = useRoute(); const router = useRouter(); const auth = useAuthStore()
const formRef = ref<FormInstance>(); const loading = ref(false); const error = ref('')
const form = reactive({ username: '', password: '' })
const rules: FormRules = {
  username: [{ required: true, message: 'Enter your username.', trigger: 'blur' }],
  password: [{ required: true, message: 'Enter your password.', trigger: 'blur' }]
}
async function submit() {
  if (!await formRef.value?.validate().catch(() => false)) return
  loading.value = true; error.value = ''
  try {
    await auth.login(form.username.trim(), form.password)
    ElMessage.success('Signed in successfully.')
    router.replace(String(route.query.redirect || '/'))
  } catch (e: any) {
    error.value = e.response?.data?.detail || 'Sign-in failed. Check your username and password.'
  } finally { loading.value = false }
}
</script>

<template>
  <main class="login-page">
    <section class="login-shell">
      <aside>
        <div class="school-brand"><span class="brand-mark"><b>NEAU</b><i>1948</i></span><div><strong>Northeast Agricultural University</strong><small>RESEARCH DATA PLATFORM</small></div></div>
        <p class="eyebrow">SECURE RESEARCH DATA ACCESS</p>
        <h1>Pig Enhancer<br/>Regulatory Database</h1>
        <p class="intro">An integrated research platform for porcine enhancers, tissue specificity, multi-omics annotations, and regulatory networks.</p>
        <div class="security-note"><span>01</span><div><strong>Account Security</strong><small>JWT sessions · bcrypt password protection · sign-in auditing</small></div></div>
        <div class="security-note"><span>02</span><div><strong>Role-based Access</strong><small>Administrators · researchers · students · visitors</small></div></div>
        <small class="assembly">PERDB · Reference assembly Sscrofa11.1</small>
      </aside>
      <section class="login-card">
        <router-link class="back-home" to="/">← Return to the database</router-link>
        <div class="card-heading"><span>USER LOGIN</span><h2>Welcome back</h2><p>Sign in to access your profile and authorized data management tools.</p></div>
        <el-alert v-if="error" :title="error" type="error" show-icon :closable="false" />
        <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @keyup.enter="submit">
          <el-form-item label="Username" prop="username"><el-input v-model="form.username" size="large" :prefix-icon="User" placeholder="Enter your username" autocomplete="username" /></el-form-item>
          <el-form-item label="Password" prop="password"><el-input v-model="form.password" size="large" :prefix-icon="Lock" placeholder="Enter your password" type="password" show-password autocomplete="current-password" /></el-form-item>
          <el-button type="primary" size="large" :loading="loading" class="submit" @click="submit">Sign In</el-button>
        </el-form>
        <div class="login-foot"><span>Accounts are provisioned by a system administrator.</span><router-link to="/help">Need help?</router-link></div>
      </section>
    </section>
    <footer><span>PERDB ACCOUNT SERVICE</span><i/>Account service connected to MySQL</footer>
  </main>
</template>

<style scoped lang="scss">
.login-page{position:relative;min-height:100vh;display:grid;place-items:center;padding:38px;background:#eef4ef;background-image:radial-gradient(circle at 15% 18%,rgba(200,164,90,.13),transparent 24rem),linear-gradient(rgba(11,107,67,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(11,107,67,.045) 1px,transparent 1px);background-size:auto,44px 44px,44px 44px}
.login-shell{width:min(1040px,100%);min-height:620px;display:grid;grid-template-columns:1.02fr .98fr;background:#fff;border:1px solid #cbd9d1;border-radius:16px;overflow:hidden;box-shadow:0 28px 70px rgba(7,61,44,.15)}
aside{position:relative;padding:50px;color:#fff;background:linear-gradient(145deg,#052f23,#07583b);overflow:hidden}
aside:before{content:"";position:absolute;inset:0;opacity:.12;background-image:linear-gradient(rgba(255,255,255,.18) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.18) 1px,transparent 1px);background-size:58px 58px}
aside:after{content:"";position:absolute;width:350px;height:350px;right:-185px;bottom:-180px;border:1px solid rgba(230,211,157,.24);border-radius:50%;box-shadow:0 0 0 46px rgba(255,255,255,.025),0 0 0 92px rgba(255,255,255,.018)}
aside>*{position:relative;z-index:1}
.school-brand{display:flex;align-items:center;gap:12px}.school-brand>div{display:grid;gap:4px}.school-brand strong{font:700 14px "Noto Serif SC","Songti SC",serif;letter-spacing:.07em}.school-brand small{color:#8eaf9d;font:7px ui-monospace,monospace;letter-spacing:.11em}
.brand-mark{position:relative;width:52px;height:52px;display:grid;place-content:center;border:1px solid rgba(232,213,160,.7);border-radius:50%;text-align:center;font-family:Georgia,serif;line-height:.85}.brand-mark:after{content:"";position:absolute;inset:4px;border:1px solid rgba(232,213,160,.2);border-radius:50%}.brand-mark b{font-size:10px;letter-spacing:.05em}.brand-mark i{margin-top:4px;color:#d5b866;font-size:7px;font-style:normal;letter-spacing:.16em}
.eyebrow{margin:48px 0 15px;color:#8faf9e;font:9px ui-monospace,monospace;letter-spacing:.15em}
aside h1{margin:0;color:#fff;font:700 40px/1.35 "Noto Serif SC","Songti SC",serif;letter-spacing:.04em}aside h1:after{content:"";display:block;width:48px;height:3px;margin-top:20px;background:#d1ad61}
.intro{max-width:360px;margin:18px 0 34px;color:#b5cbbf;line-height:1.9}
.security-note{display:flex;gap:14px;padding:15px 0;border-top:1px solid rgba(255,255,255,.13)}.security-note>span{color:#c4a458;font:9px ui-monospace,monospace}.security-note strong,.security-note small{display:block}.security-note strong{font-size:12px}.security-note small{margin-top:6px;color:#85a492;font-size:9px}
.assembly{position:absolute;bottom:35px;color:#6e9682;font:8px ui-monospace,monospace;letter-spacing:.1em}
.login-card{position:relative;padding:62px 58px}.back-home{position:absolute;top:25px;right:28px;color:#71877b;font-size:10px}.back-home:hover{color:#0b6b43}
.card-heading>span{color:#0b6b43;font:700 9px ui-monospace,monospace;letter-spacing:.15em}.card-heading h2{margin:11px 0 8px;color:#17372c;font:700 31px "Noto Serif SC","Songti SC",serif}.card-heading p{margin:0 0 30px;color:#71827a;font-size:12px}
.el-alert{margin-bottom:18px}.el-form-item{margin-bottom:23px}.login-card :deep(.el-form-item__label){color:#415d50;font-size:11px;font-weight:700}.login-card :deep(.el-input__wrapper){min-height:46px}.submit{width:100%;height:46px;margin-top:7px}.login-foot{display:flex;justify-content:space-between;margin-top:27px;color:#84948c;font-size:10px}.login-foot a{color:#0b6b43;font-weight:700}
.login-page>footer{position:fixed;bottom:14px;display:flex;align-items:center;gap:8px;color:#82938a;font:8px ui-monospace,monospace;letter-spacing:.09em}.login-page>footer span{color:#477161}.login-page>footer i{width:5px;height:5px;border-radius:50%;background:#44a272}
@media(max-width:760px){.login-page{padding:16px}.login-shell{min-height:auto;grid-template-columns:1fr}.login-shell aside{display:none}.login-card{padding:64px 28px 42px}.login-page>footer{display:none}}
</style>
