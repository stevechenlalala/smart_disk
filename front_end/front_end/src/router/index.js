// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'

const Chat = () => import('@/views/chat.vue')
const Login = () => import('@/views/login.vue')
const Feedback = () => import('@/views/feedback.vue')
const Share = () => import('@/views/share.vue')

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
    component: Share
  },
  {
    path: '/feedback',
    name: 'Feedback',
    component: Feedback
    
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
