<template>
  <div class="app-container">
    <!-- 导航栏组件 -->
    <NavBar />
    
    <!-- 主内容区域 -->
    <main class="main-content">
      <router-view v-slot="{ Component }">
        <transition name="fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </main>
  </div>
</template>

<script>
import { onMounted, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import NavBar from './components/NavBar.vue';

export default {
  name: 'App',
  components: {
    NavBar
  },
  setup() {
    const router = useRouter();
    
    // 全局错误处理
    const handleGlobalError = (event) => {
      console.error('全局错误捕获:', event.error);
      // 仅在控制台记录错误，不向后端上报
    };
    
    // 添加全局错误监听
    onMounted(() => {
      window.addEventListener('error', handleGlobalError);
      
      // 添加路由错误处理
      router.onError((error) => {
        console.error('路由错误:', error);
        router.push('/');
      });
    });
    
    // 移除全局错误监听
    onUnmounted(() => {
      window.removeEventListener('error', handleGlobalError);
    });
    
    return {};
  }
};
</script>

<style>
/* 导入动画CSS */
@import 'https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css';
/* 导入Font Awesome */
@import 'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css';

/* 全局样式 */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  color: #2c3e50;
  background-color: #f5f7fa;
  min-height: 100vh;
}

.app-container {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.main-content {
  flex: 1;
  padding-bottom: 40px;
}

/* 路由过渡动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* 通用辅助类 */
.me-1 {
  margin-right: 0.25rem;
}

.me-2 {
  margin-right: 0.5rem;
}

.ms-1 {
  margin-left: 0.25rem;
}

.ms-2 {
  margin-left: 0.5rem;
}

.mb-4 {
  margin-bottom: 1rem;
}
</style>