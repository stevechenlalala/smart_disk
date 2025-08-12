// main.js
import { createApp } from 'vue'
import App from './App.vue'
import router from './src/router'
import './src/assets/style.css' 
import ripple from './src/directives/ripple'
import ElementPlus from 'element-plus';
import 'element-plus/dist/index.css'; // 样式别忘了引入



const app = createApp(App)
app.directive('ripple', ripple)
app.use(router)
app.use(ElementPlus); // 注册 ElementPlus
app.mount('#app')
