import '@fontsource-variable/geist'
import { createApp } from 'vue'
import App from './App.vue'
import './ui/style.css'
import './ui/templates.css'

createApp(App).mount('#app')

if (window.top === window && 'serviceWorker' in navigator) {
  const worker = new URL(import.meta.env.BASE_URL + 'worker.js', window.location.origin)
  void navigator.serviceWorker.register(worker).catch(() => undefined)
}
