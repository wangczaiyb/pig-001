import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import en from 'element-plus/es/locale/lang/en'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'
import pinia from './stores/pinia'
import './styles/global.scss'

createApp(App).use(pinia).use(router).use(ElementPlus, { locale: en }).mount('#app')
