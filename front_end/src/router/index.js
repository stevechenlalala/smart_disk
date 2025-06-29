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

export default router
