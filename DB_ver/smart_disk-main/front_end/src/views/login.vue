<template>
  <div class="page-wrapper">
    <main class="main-content">
      <div class="container">

        <!-- 顶部标题 -->
        <h1 class="title">欢迎使用灵阅智评</h1>
        <!-- <p class="subtitle">请选择登录方式</p> -->



        <!-- 中部内容区域 -->
        <div class="content-area">
          <!-- ✅ 扫码登录区 -->
          <div v-if="loginMode === 'scan'" id="auth-section">
            <button id="auth-button" class="auth-btn" @click="getDeviceCode">获取授权二维码</button>
            <!-- <button class="auth-btn" style="margin-top: 10px;" @click="simulateLogin">🛠 测试直接登录</button> -->

            <div id="qr-display" class="qr-container" v-if="qrData">
              <p>请使用百度网盘APP扫码授权</p>
              <img id="qr-image" class="qr-image" :src="qrData.qrcode_base64" alt="授权二维码" />
              <div class="status-box">{{ statusMessage }}</div>
              <div class="fallback" v-if="qrData.user_code">
                <p>备用方式：</p>
                <p>验证码：<strong>{{ qrData.user_code }}</strong></p>
                <p>地址访问：
                  <a :href="qrData.verification_url" target="_blank">{{ qrData.verification_url }}</a>
                </p>
              </div>
            </div>
          </div>

          <!-- 🔐 账号密码登录区 -->
          <div v-if="loginMode === 'account'" class="account-area">
            <input v-model="accountNumber" placeholder="请输入账号" />
            <input v-model="password" type="password" placeholder="请输入密码" />
            <label>登录身份：</label>
            <select v-model="loginRole">
              <option value="user">普通用户</option>
              <option value="admin">管理员</option>
            </select>
            <div class="btn-row">
              <button @click="handleLogin">登录</button>
            </div>
          </div>
        </div>

        <!-- 底部链接切换 -->
        <div class="footer-nav">
          <span @click="loginMode = 'account'" :class="{ active: loginMode === 'account' }">账号登录</span>
          <span @click="loginMode = 'scan'" :class="{ active: loginMode === 'scan' }">百度网盘扫码登录</span>
          <span @click="router.push('/register')">注册账号</span>
        </div>

      </div>
    </main>
  </div>
</template>




<script setup>
import { ref } from 'vue'
import {useRoute, useRouter} from 'vue-router'
import axios from 'axios'
//import Sidebar from '@/components/Sidebar.vue'
//import { getDeviceCode, checkAuthStatus } from '@/api/index.js';

const router = useRouter()
const route = useRoute()
const redirectUrl = ref(route.query.redirect_url || '/chat')
const qrData = ref(null)
const statusMessage = ref('')
const loading = ref(false)

// const startScanLogin = async () => {
//   const { device_code, qr_url } = await getDeviceCode();
//   // 渲染二维码并轮询 checkAuthStatus()
// };

//新增用户与管理员登录
// 表单字段
const loginMode = ref('scan') // 'scan' | 'account'
const accountNumber = ref('')
const password = ref('')
const loginRole = ref('user') // 'user' | 'admin'

const handleLogin = async () => {
  if (!accountNumber.value || !password.value) {
    alert('请输入账号和密码')
    return
  }

  try {
    const url =
      loginRole.value === 'admin'
        ? '/api/login_admin'
        : '/api/login_user'

    const res = await axios.post(url, {
      account_number: accountNumber.value,
      password: password.value
    })

    const data = res.data
    localStorage.setItem('access_token', data.token || 'mock-token') // 你可以用 JWT 替换
    localStorage.setItem('user_role', data.role || 'teacher')
    localStorage.setItem('user_name', data.nickname || data.name || '')

    localStorage.setItem('account_number', data.account_number)  // ✅ 必须确保 data.account_number 是从后端返回的
    localStorage.setItem('baidu_id', data.baidu_id || '')


    // 登录成功跳转
    if (loginRole.value === 'admin') {
      router.push('/setting') // 管理员跳转
    } else {
      router.push('/workbench')
    }
  } catch (err) {
    alert(err.response?.data?.msg || '登录失败')
  }
}



const getDeviceCode = async () => {
  loading.value = true
  statusMessage.value = '正在获取二维码...'
  try {
    const res = await fetch('/get_device_code')
    qrData.value = await res.json()
    statusMessage.value = '等待扫码授权...'
    checkAuthStatus()
  } catch (err) {
    statusMessage.value = '❌ 获取二维码失败，请重试'
  } finally {
    loading.value = false
  }
}

const checkAuthStatus = () => {
  let retryCount = 0
  const poll = async () => {
    try {
      const res = await fetch(`/check_auth?redirect_url=${encodeURIComponent(redirectUrl.value)}`)
      const data = await res.json()
      if (data.status === 'success') {
        localStorage.setItem('access_token', data.access_token)
        // 🚨🚨 成功后立刻用 access_token 获取 baidu_id
        const baiduRes = await axios.get('/api/get_baidu_id', {
          params: { access_token: data.access_token }
        })
        const openid = baiduRes.data.baidu_id
        localStorage.setItem('baidu_id', openid)

        // 试图用 openid 登录/注册
        try {
          const loginRes = await axios.post('/api/login_baidu', {
            baidu_id: openid,
            nickname: baiduRes.data.nickname || '扫码用户'
          })
          if (loginRes.data.account_number) {
            localStorage.setItem('account_number', loginRes.data.account_number)
            localStorage.setItem('nickname', loginRes.data.nickname)
          }
        } catch (e) {
          console.warn('百度账号未绑定，当前为游客登录')
        }

        statusMessage.value = '✅ 授权成功，即将跳转...'
        setTimeout(() => router.push('/chat'), 1000)
      } else if (data.status === 'authorization_pending') {
        statusMessage.value = '⏳ 等待扫码授权...'
        setTimeout(poll, 5000)
      } else {
        statusMessage.value = `❌ 授权失败：${data.message || '未知错误'}`
      }
    } catch (err) {
      statusMessage.value = '❌ 网络错误'
    }
  }
  poll()
}



const simulateLogin = () => {
  localStorage.setItem('access_token', 'mock-token')  // ✅ 写入假的 token
  statusMessage.value = '✅ 模拟登录成功，即将跳转...'
  setTimeout(() => {
    router.push('/chat')
  }, 1000)
}
</script>

<style scoped>

  .container {
            max-width: 500px;
            width: 90%;
            margin: 0 auto;
            padding: 30px;
            background: rgba(255, 255, 255, 0.92);
            border-radius: 20px;
            box-shadow: 0 15px 35px rgba(0, 0, 0, 0.2);
            backdrop-filter: blur(10px);
            position: relative;
            z-index: 10;
            text-align: center;
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }

        .container:hover {
            transform: translateY(-5px);
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.25);
        }

        h1 {
            color: #2c3e50;
            margin-bottom: 25px;
            font-weight: 600;
            font-size: 28px;
        }

        /* 按钮样式 */
        .auth-btn {
            padding: 14px 32px;
            font-size: 16px;
            background: #2196F3;
            color: white;
            border: none;
            border-radius: 50px;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: 0 4px 15px rgba(33, 150, 243, 0.3);
            font-weight: 500;
            letter-spacing: 0.5px;
            position: relative;
            overflow: hidden;
        }

        .auth-btn:hover {
            background: #0d8bf2;
            box-shadow: 0 6px 20px rgba(33, 150, 243, 0.4);
            transform: translateY(-2px);
        }

        .auth-btn:active {
            transform: translateY(1px);
            box-shadow: 0 2px 10px rgba(33, 150, 243, 0.3);
        }

        .auth-btn:disabled {
            background: #90caf9;
            cursor: not-allowed;
            transform: none;
            box-shadow: none;
        }

        /* 二维码容器 */
        .qr-container {
            text-align: center;
            margin: 25px 0;
            padding: 20px;
            background: white;
            border-radius: 15px;
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.05);
            transition: all 0.3s ease;
        }

        .qr-container:hover {
            box-shadow: 0 8px 25px rgba(0, 0, 0, 0.1);
        }

        .qr-image {
            width: 200px;
            height: 200px;
            border-radius: 12px;
            object-fit: cover;
            border: 1px solid #f0f0f0;
            transition: transform 0.3s ease;
        }

        .qr-image:hover {
            transform: scale(1.03);
        }

        .status-box {
            margin: 20px 0;
            min-height: 50px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 16px;
            color: #555;
        }

        /* 加载动画 */
        .loader {
            border: 4px solid rgba(52, 152, 219, 0.2);
            border-top: 4px solid #3498db;
            border-radius: 50%;
            width: 30px;
            height: 30px;
            animation: spin 1s linear infinite;
            margin: 0 auto;
        }

        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        /* 备用方式样式 */
        .fallback {
            margin-top: 20px;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 12px;
            text-align: left;
            border-left: 4px solid #2196F3;
        }

        .fallback p {
            margin: 10px 0;
            color: #444;
        }

        .fallback strong {
            color: #2196F3;
            font-size: 18px;
        }

        .fallback a {
            color: #2196F3;
            text-decoration: none;
            word-break: break-all;
            display: inline-block;
            margin-top: 5px;
            transition: color 0.3s;
        }

        .fallback a:hover {
            color: #0d8bf2;
            text-decoration: underline;
        }

        /* 响应式调整 */
        @media (max-width: 600px) {
            .container {
                padding: 20px;
                width: 85%;
            }

            h1 {
                font-size: 24px;
            }

            .qr-image {
                width: 180px;
                height: 180px;
            }
        }

/* 用户登录相关 */

.title {
  font-size: 24px;
  font-weight: bold;
  color: #333;
}

.subtitle {
  font-size: 14px;
  color: #888;
  margin-bottom: 25px;
}
/* 表单区域 */
.account-area {
  display: flex;
  flex-direction: column;
  gap: 12px;
  text-align: left;
}

.account-area input,
.account-area select {
  width: 100%;
  padding: 10px 12px;
  border-radius: 10px;
  border: 1px solid #ccc;
  font-size: 15px;
}

.btn-row {
  display: flex;
  justify-content: center;
  margin-top: 12px;
}

.btn-row button {
  padding: 10px 24px;
  border: none;
  background: #2196F3;
  color: white;
  border-radius: 20px;
  font-weight: 600;
  cursor: pointer;
  transition: 0.2s;
}

.btn-row button:hover {
  background: #1976d2;
}

/* 底部链接导航 */
.footer-nav {
  display: flex;
  justify-content: center;
  gap: 30px;
  font-size: 14px;
  color: #666;
  border-top: 1px solid #eee;
  padding-top: 12px;
}

.footer-nav span {
  cursor: pointer;
}

.footer-nav .active {
  color: #2196F3;
  font-weight: bold;
}

</style>