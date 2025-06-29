// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'
import SmartGrader from '@/views/SmartGrader.vue';

const Chat = () => import('@/views/chat.vue')
const Login = () => import('@/views/login.vue')
const Workbench = () => import('@/views/workbench.vue')
const Feedback = () => import('@/views/feedback.vue')
const Share = () => import('@/views/share.vue')
const Setting = () => import('@/views/setting.vue')

const routes = [
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/login.vue')  // 直接渲染登录组件
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/login.vue')
  },
  {
    path: '/chat',
    name: 'Chat',
    component: () => import('@/views/chat.vue')
  },
  {
    path: '/workbench',
    name: 'Workbench',
    component: Workbench
  },
  {
    path: '/share',
    name: 'Share',
    component: Share
  },
  {
    path: '/feedback',
    name: 'Feedback',
    component: Feedback
    
  },
   {
     path: '/smart-grader',
     name: 'SmartGrader',
     component: () => import('@/views/SmartGrader.vue'),
   },
  {
    path: '/setting',
    name: 'Setting',
    component: Setting
    
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/login'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由全局守卫：拦截未登录访问
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token');
  const whitelist = ['/login', '/']; // 允许匿名访问的路径

  if (whitelist.includes(to.path)) {
    next(); // 登录页可随时访问
  } else {
    if (token) {
      next(); // 有 token 就放行
    } else {
      next({ path: '/login', query: { redirect: to.fullPath } }); // 重定向到登录页
    }
  }
})

export default router
