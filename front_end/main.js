// main.js
import { createApp } from 'vue'
import App from './App.vue'
import router from './src/router'
import './src/assets/style.css' 
import ripple from './src/directives/ripple'

const app = createApp(App)
app.directive('ripple', ripple)
app.use(router)
app.mount('#app')
