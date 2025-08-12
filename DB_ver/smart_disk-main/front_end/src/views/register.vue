<template>
  <div class="page-wrapper">
    <main class="main-content">
      <div class="chat-container" style="max-width: 460px;">
        <h2 style="text-align:center;">用户注册</h2>
        <form @submit.prevent="handleRegister" style="margin-top: 20px;">
          <label>账号：</label>
          <input v-model="accountNumber" required placeholder="请输入手机号或邮箱" />

          <label>昵称：</label>
          <input v-model="nickname" required placeholder="请输入昵称（教师名）" />

          <label>密码：</label>
          <input type="password" v-model="password" required placeholder="设置密码" />

          <label>确认密码：</label>
          <input type="password" v-model="confirmPassword" required placeholder="请再次输入密码" />

          <!-- 年级（可选） -->
         <label>年级（可选）：</label>
          <select v-model="grade">
           <option value="">未选择</option>
           <option v-for="g in meta.grades" :key="g" :value="g">{{ g }}</option>
         </select>

<!-- 学科（可选） -->
 <label>学科（可选）：</label>
          <select v-model="subjects">
           <option value="">未选择</option>
           <option v-for="g in meta.subjects" :key="g" :value="g">{{ g }}</option>
         </select>


<!-- 学习目标（可选） -->
<label>目标（可选）：</label>
<select v-model="goal">
  <option value="">未选择</option>
  <option v-for="g in meta.goals" :key="g" :value="g">{{ g }}</option>
</select>


          

          <!-- ❌ 身份选择已删除 -->

          <button type="submit" class="auth-btn" style="margin-top: 20px; width: 100%;">注册</button>
        </form>

        <p class="go-login">
          已有账号？
          <router-link to="/login" style="color: #2196f3; text-decoration: underline;">去登录</router-link>
        </p>
      </div>
    </main>
  </div>
</template>

<script setup>
import { reactive, ref,  onMounted } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'

const router = useRouter()
const accountNumber = ref('')
const nickname = ref('')
const password = ref('')
const confirmPassword = ref('')

const subjects = ref('')  // 学科多选：数组
const grade = ref('')     // 年级：字符串
const goal  = ref('')     // 目标：字符串


// 元数据
const meta = reactive({ stages: [], subjects: [], grades: [], goals: [] })

onMounted(async () => {
  try {
    const { data } = await axios.get('/api/subjects_meta')
    meta.subjects = data.subjects || []
    meta.grades   = data.grades   || []
    meta.goals    = data.goals    || []
  } catch (e) {
    console.warn('subjects_meta 加载失败', e)
  }
})


const handleRegister = async () => {
  if (password.value !== confirmPassword.value) {
    alert('两次密码输入不一致')
    return
  }

  try {
    const res = await axios.post('/api/register_user', {
      account_number: accountNumber.value,
      password: password.value,
      nickname: nickname.value,
      role: 'teacher' , // ✅ 直接指定角色

          // 新增三项（可为空）
      subjects: subjects.value,
      grade: grade.value,
      goal:  goal.value


    },{headers: { 'Content-Type': 'application/json' }})
    alert(res.data.msg || '注册成功')
    router.push('/login')
  } catch (err) {
    alert(err.response?.data?.msg || '注册失败')
  }
}
</script>

<style scoped>
label {
  display: block;
  margin-top: 16px;
  margin-bottom: 6px;
  font-weight: 500;
  color: #333;
}

input {
  width: 100%;
  padding: 10px 14px;
  border-radius: 10px;
  border: 1px solid #ccc;
  font-size: 15px;
  box-sizing: border-box;
}

.go-login {
  margin-top: 20px;
  text-align: center;
  font-size: 14px;
  color: #666;
}

.subject-box { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:8px; }
.subject-item { border:1px solid #e5e7eb; padding:4px 8px; border-radius:6px; }

</style>