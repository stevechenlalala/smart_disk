<template>
  <div class="page-wrapper">
    <Sidebar />
    <div class="main-content">
      <div class="settings-page">
        <h2>设置</h2>

        <!-- 用户信息展示 -->
        <div class="user-info-box">
          <label>当前账号：</label>
          <input type="text" :value="account" disabled />

          <label>当前昵称：</label>
          <input type="text" v-model="nickname" />
        </div>

        <!-- 绑定状态显示和按钮 -->
<div class="binding-box">
  <label>百度账号绑定状态：</label>
  <div style="margin-bottom: 10px;">
    <span>{{ isBound ? '✅ 已绑定' : '❌ 未绑定' }}</span>
  </div>

<button v-if="!isBound" class="auth-btn" @click="startScanToBind">
  扫码绑定百度账号
</button>
</div>

<!-- 显示绑定表单 -->
<div v-if="needBindUser" class="bind-user-box">
  <h3>绑定已有账号</h3>
  <input v-model="bindAccount" placeholder="请输入账号">
  <input v-model="bindPassword" placeholder="请输入密码" type="password">
  <button class="auth-btn" @click="bindUserAccount">绑定已有账号</button>
</div>

<!-- 修改昵称与修改密码并排按钮 -->
<div class="button-row">
  <button class="auth-btn half" @click="updateNickname">修改昵称</button>
  <button class="auth-btn half" @click="showPwdForm = !showPwdForm">
    {{ showPwdForm ? '取消修改密码' : '修改密码' }}
  </button>
</div>

        <!-- 修改密码表单（默认隐藏） -->
        <div v-if="showPwdForm" class="password-change-box">
          <label>旧密码：</label>
          <input type="password" v-model="oldPassword" />

          <label>新密码：</label>
          <input type="password" v-model="newPassword" />

          <label>确认新密码：</label>
          <input type="password" v-model="confirmPassword" />

          <button class="auth-btn" @click="updatePassword">确认修改密码</button>
        </div>


<!-- 小型注销按钮：左下角 -->
<div class="delete-account-link">
  <span @click="handleDeleteAccount">注销账号</span>
</div>



        <!-- 退出登录 -->
        <div class="logout-wrapper">
          <button class="logout-btn" @click="logout">退出登录</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'
import Sidebar from '@/components/Sidebar.vue'


const router = useRouter()

const account = ref('')
const nickname = ref('')
const oldPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const showPwdForm = ref(false)

const needBindUser = ref(false)
const bindAccount = ref('')
const bindPassword = ref('')


const fetchUserInfo = async () => {
  try {
    const accountStored = localStorage.getItem('account_number')
    if (!accountStored) {
      alert('未登录，缺少账号信息')
      return
    }

    const res = await axios.get('/api/user_info', {
      params: { account_number: accountStored }
    })

    console.log('✅ 用户信息获取成功:', res.data)

    // 加个判断防止出错
    if (res.data && res.data.account_number && res.data.nickname) {
      account.value = res.data.account_number
      nickname.value = res.data.nickname
    } else {
      alert('返回结构不符合预期')
    }

  } catch (err) {
    console.error('❌ 获取用户信息失败:', err)
    alert('无法获取用户信息')
  }
}



onMounted(() => {
  fetchUserInfo()
  checkBinding()

  const baiduId = localStorage.getItem('baidu_id')
  const account = localStorage.getItem('account_number')

    needBindUser.value = !!baiduId && !account
})

// updateNickname 增加 account_number
const updateNickname = async () => {
  try {
    const res = await axios.post('/api/update_nickname', {
      account_number: account.value,
      nickname: nickname.value
    })
    alert(res.data.msg || '昵称已更新')
  } catch (err) {
    alert(err.response?.data?.msg || '修改失败')
  }
}

// updatePassword 增加 account_number
const updatePassword = async () => {
  if (newPassword.value !== confirmPassword.value) {
    alert('两次输入的新密码不一致')
    return
  }

  try {
    const res = await axios.post('/api/update_password', {
      account_number: account.value,
      old_password: oldPassword.value,
      new_password: newPassword.value
    })
    alert(res.data.msg || '密码修改成功')
    oldPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
    showPwdForm.value = false
  } catch (err) {
    alert(err.response?.data?.msg || '修改失败')
  }
}

const logout = () => {
  localStorage.removeItem('access_token')
  localStorage.clear()
  router.replace('/login')
}

// 百度网盘
const isBound = ref(false)

const checkBinding = async () => {
  const baiduId = localStorage.getItem('baidu_id')
  isBound.value = !!baiduId  // 只要本地有就视为绑定
}



const bindBaidu = async () => {
  const account_number = localStorage.getItem('account_number');
  const baidu_id = localStorage.getItem('baidu_id');
  try {
    const res = await axios.post('/api/bind_baidu', {
      account_number,
      baidu_id,
      password: yourInputPassword.value // 页面输入的密码
    });
    alert(res.data.msg);
  } catch (err) {
    alert(err.response.data.msg || '绑定失败');
  }
};


const startScanToBind = () => {
  // 跳转到扫码页 or 弹出扫码框
  router.push('/scan_bind')
}

const bindUserAccount = async () => {
  try {
    const res = await axios.post('/api/bind_baidu', {
      baidu_id: localStorage.getItem('baidu_id'),
      account_number: bindAccount.value,
      password: bindPassword.value
    })
    alert(res.data.msg || '绑定成功')
    localStorage.setItem('account_number', bindAccount.value)
    location.reload()
  } catch (err) {
    alert(err.response?.data?.msg || '绑定失败')
  }
}




const handleDeleteAccount = async () => {
  const confirmed = confirm('注销账号将删除所有数据且无法恢复，是否继续？')
  if (!confirmed) return

  const account = localStorage.getItem('account_number')
  const password = prompt('请输入当前密码以确认注销：')
  if (!password) return

  try {
    const res = await axios.post('/api/delete_user', {
      account_number: account,
      password
    })
    alert(res.data.msg || '注销成功')
    localStorage.clear()
    router.replace('/login')
  } catch (err) {
    alert(err.response?.data?.msg || '注销失败')
  }
}





</script>

<style scoped>
.main-content {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  flex-direction: column;
  color: white;
}

.settings-page {
  max-width: 460px;
  width: 100%;
  background-color: rgba(255, 255, 255, 0.1);
  padding: 30px;
  border-radius: 20px;
  backdrop-filter: blur(10px);
  color: white;
}

.settings-page h2 {
  font-size: 32px;
  margin-bottom: 20px;
  text-align: center;
}

label {
  display: block;
  margin-top: 16px;
  margin-bottom: 6px;
  font-weight: 500;
  color: white;
}

input {
  width: 100%;
  padding: 10px 14px;
  border-radius: 10px;
  border: 1px solid #ccc;
  font-size: 15px;
  box-sizing: border-box;
  margin-bottom: 10px;
}

.button-row {
  display: flex;
  gap: 10px;
  margin-top: 10px;
}

.auth-btn.half {
  flex: 1;
  padding: 12px;
  background-color: #2196F3;
  border: none;
  color: white;
  font-size: 15px;
  font-weight: bold;
  border-radius: 30px;
  cursor: pointer;
  transition: background-color 0.3s ease;
  text-align: center;
}

.auth-btn.half:hover {
  background-color: #1976d2;
}

.logout-wrapper {
  text-align: center;
  margin-top: 40px;
}
.logout-wrapper {
  text-align: center;
  margin-top: 30px;
}

.logout-btn {
  padding: 12px 28px;
  font-size: 16px;
  background-color: #f44336;
  border: none;
  border-radius: 8px;
  color: white;
  cursor: pointer;
  transition: background-color 0.3s ease;
}

.logout-btn:hover {
  background-color: #d32f2f;
}

.binding-box {
  margin-top: 30px;
  padding-top: 10px;
  border-top: 1px dashed #ccc;
}

.delete-account-link {
  position: absolute;
  bottom: 20px;
  right: 30px;
  font-size: 13px;
  color: #ffffff;
  cursor: pointer;
  transition: color 0.3s;
}

.delete-account-link:hover {
  color: #ff4d4f;
  text-decoration: underline;
}




</style>
