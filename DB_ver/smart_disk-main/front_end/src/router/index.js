// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'
import axios from 'axios'



const Chat = () => import('@/views/chat.vue')
const Login = () => import('@/views/login.vue')
const Workbench = () => import('@/views/workbench.vue')
const Feedback = () => import('@/views/feedback.vue')
const Share = () => import('@/views/share.vue')
const Setting = () => import('@/views/setting.vue')
const SmartGrader = () => import('@/views/SmartGrader.vue')
const Annotator = () => import('@/views/Annotator.vue') // ✅ 新增
const Register = () => import('@/views/register.vue')//注册
const MyResources = () => import('@/views/my-resources.vue')
const MyFavorites = () => import('@/views/MyFavorites.vue')
const admin = () => import('@/views/admin.vue')


const routes = [
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/login.vue')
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
    component: SmartGrader
  },
  {
    path: '/annotate/:folder', // ✅ 加入 Annotator 页面路由
    name: 'Annotator',
    component: Annotator
  },
  {
    path: '/setting',
    name: 'Setting',
    component: Setting
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/login'
  },

  {
    path: '/register',
    name: 'Register',
    component: Register
  },

  {
  path: '/my-resources',
  name: 'MyResources',
  component: MyResources
},

{
  path: '/my-favorites',
  name: 'MyFavorites',
  component: MyFavorites
},

 { path: '/admin', name: 'admin', component: admin, meta: { requiresAdmin: true } },

]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由全局守卫：拦截未登录访问
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token');
  const whitelist = ['/login', '/', '/register']; // 允许匿名访问的路径


    // 管理员专属路由交给下面那个“管理员守卫”处理，这里不拦
  if (to.meta.requiresAdmin) {
    return next()
  }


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

router.beforeEach(async (to, from, next) => {
  if (to.meta.requiresAdmin) {
    if (localStorage.getItem('is_admin') !== '1') {
      return next({ path: '/login', query: { admin: 1, redirect_url: to.fullPath } })
    }
    try {
      await axios.get('/api/admin/me', { withCredentials: true })
      return next()
    } catch {
      localStorage.removeItem('is_admin')
      return next({ path: '/login', query: { admin: 1, redirect_url: to.fullPath } })
    }
  }
  next()
})


export default router
