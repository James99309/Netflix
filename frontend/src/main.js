import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'
import './assets/tokens.css'
import './assets/nf-data-table.css'
import { vDataTable } from './composables/nf-data-table.js'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.directive('data-table', vDataTable)
app.mount('#app')
