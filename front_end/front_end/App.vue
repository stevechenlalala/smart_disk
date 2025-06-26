<template>
  <div id="app">
    <!-- 背景圆形装饰 -->
    <div class="background-circles"></div>
    <!-- 路由页面注入位置 -->
    <router-view />
  </div>
</template>

<script setup>
// 根组件暂无需额外逻辑
</script>

<style>
@import url('https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css');

body, html {
  margin: 0;
  padding: 0;
  height: 100%;
  font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
}

#app {
  height: 100%;
  position: relative;
  overflow: hidden;
}

.background-circles::before,
.background-circles::after {
  content: "";
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.1);
  z-index: -1;
}

.background-circles::before {
  width: 300px;
  height: 300px;
  top: -150px;
  left: -150px;
}

.background-circles::after {
  width: 200px;
  height: 200px;
  bottom: -100px;
  right: -100px;
}
</style>
