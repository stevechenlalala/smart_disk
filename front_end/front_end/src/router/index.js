// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'

const Chat = () => import('@/views/chat.vue')
const Login = () => import('@/views/login.vue')

const routes = [
  {
    path: '/',
    redirect: '/login'
  },
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/chat',
    name: 'Chat',
    component: Chat
  },
  {
    path: '/share',
    name: 'Share',
    component: {
      template: '<div style="padding:2rem;text-align:center;"><h2>资源广场功能开发中...</h2></div>'
    }
  },
  {
    path: '/feedback',
    name: 'Feedback',
    component: {
      template: '<div style="padding:2rem;text-align:center;"><h2>问题反馈功能开发中...</h2></div>'
    }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: {
      template: '<div style="padding:2rem;text-align:center;"><h2>设置功能开发中...</h2></div>'
    }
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
