<template>
  <div class="login-container animate__animated animate__fadeIn">
    <div class="login-card">
      <div class="login-header">
        <h2 class="login-title">
          <i class="fas fa-film me-2"></i>电影情感分析系统
        </h2>
        <p class="login-subtitle">登录您的账户</p>
      </div>

      <el-form 
        ref="loginFormRef" 
        :model="loginForm" 
        :rules="loginRules" 
        label-position="top"
        @submit.prevent="handleLogin"
      >
        <el-form-item label="用户名" prop="username">
          <el-input 
            v-model="loginForm.username" 
            prefix-icon="User" 
            placeholder="请输入用户名"
            @keyup.enter="focusPassword"
          />
        </el-form-item>

        <el-form-item label="密码" prop="password">
          <el-input 
            v-model="loginForm.password" 
            prefix-icon="Lock" 
            type="password" 
            placeholder="请输入密码"
            show-password
            @keyup.enter="submitForm"
          />
        </el-form-item>

        <div class="login-options">
          <el-checkbox v-model="rememberMe">记住我</el-checkbox>
          <el-button type="text" @click="forgotPassword">忘记密码?</el-button>
        </div>

        <div class="login-actions">
          <el-button 
            type="primary" 
            :loading="loading" 
            class="login-button" 
            @click="submitForm"
          >
            {{ loading ? '登录中...' : '登录' }}
          </el-button>
        </div>
      </el-form>

      <div class="login-footer">
        <p>还没有账户? <router-link to="/register">立即注册</router-link></p>
        
        <!-- 默认账户提示 -->
        <div class="default-account-tip">
          <p><i class="fas fa-info-circle me-1"></i> 默认管理员账户:</p>
          <p>用户名: <strong>admin</strong> 密码: <strong>123456</strong></p>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, reactive, onMounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { ElMessage } from 'element-plus';
import axios from 'axios';

export default {
  name: 'LoginView',
  setup() {
    const router = useRouter();
    const route = useRoute();
    const loginFormRef = ref(null);
    const loading = ref(false);
    const rememberMe = ref(false);

    // 表单数据
    const loginForm = reactive({
      username: '',
      password: ''
    });

    // 表单验证规则
    const loginRules = {
      username: [
        { required: true, message: '请输入用户名', trigger: 'blur' },
        { min: 3, max: 20, message: '用户名长度应为3-20个字符', trigger: 'blur' }
      ],
      password: [
        { required: true, message: '请输入密码', trigger: 'blur' },
        { min: 6, max: 20, message: '密码长度应为6-20个字符', trigger: 'blur' }
      ]
    };

    // 检查是否已登录
    onMounted(() => {
      const token = localStorage.getItem('token');
      const user = localStorage.getItem('user');
      
      if (token && user) {
        try {
          // 已登录状态，重定向到首页或指定页面
          const redirectPath = route.query.redirect || '/';
          // 防止循环重定向
          if (route.path !== redirectPath) {
            router.push(redirectPath);
          }
        } catch (error) {
          console.error('重定向错误:', error);
        }
      }

      // 如果有记住的用户名，自动填充
      const rememberedUser = localStorage.getItem('rememberedUser');
      if (rememberedUser) {
        try {
          const userData = JSON.parse(rememberedUser);
          loginForm.username = userData.username || '';
          rememberMe.value = true;
        } catch (e) {
          console.error('解析记住的用户信息失败', e);
        }
      }
    });

    // 聚焦密码输入框
    const focusPassword = () => {
      const passwordInput = document.querySelector('input[type="password"]');
      if (passwordInput) {
        passwordInput.focus();
      }
    };

    // 提交表单
    const submitForm = async () => {
      if (!loginFormRef.value) return;
      
      loginFormRef.value.validate(async (valid) => {
        if (!valid) {
          ElMessage.warning('请正确填写登录信息');
          return;
        }
        
        try {
          loading.value = true;
          
          const response = await axios.post('/api/login', {
            username: loginForm.username,
            password: loginForm.password
          });
          
          if (response.data.success) {
            // 保存登录状态
            localStorage.setItem('token', response.data.token);
            localStorage.setItem('user', JSON.stringify(response.data.user));
            
            // 处理"记住我"功能
            if (rememberMe.value) {
              localStorage.setItem('rememberedUser', JSON.stringify({
                username: loginForm.username
              }));
            } else {
              localStorage.removeItem('rememberedUser');
            }
            
            ElMessage.success('登录成功');
            
            // 触发 storage 事件通知其他组件
            window.dispatchEvent(new StorageEvent('storage', {
              key: 'token',
              newValue: response.data.token
            }));
            
            // 重定向到首页或指定页面
            const redirectPath = route.query.redirect || '/';
            // 使用 replace 避免返回到登录页
            router.replace(redirectPath);
          } else {
            ElMessage.error(response.data.message || '登录失败');
          }
        } catch (error) {
          console.error('登录请求错误:', error);
          const errorMsg = error.response?.data?.message || '登录失败，请检查网络连接';
          ElMessage.error(errorMsg);
        } finally {
          loading.value = false;
        }
      });
    };

    // 忘记密码处理
    const forgotPassword = () => {
      ElMessage.info('请联系管理员重置密码');
    };

    return {
      loginFormRef,
      loginForm,
      loginRules,
      loading,
      rememberMe,
      focusPassword,
      submitForm,
      forgotPassword,
      handleLogin: submitForm
    };
  }
};
</script>

<style scoped>
/* 导入动画CSS */
@import url('https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css');
/* 导入Font Awesome */
@import url('https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css');

.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: calc(100vh - 180px);
  padding: 40px 20px;
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8f0 100%);
}

.login-card {
  width: 100%;
  max-width: 450px;
  padding: 30px;
  border-radius: 12px;
  background-color: #fff;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
  transition: transform 0.3s ease, box-shadow 0.3s ease;
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.login-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.15);
}

.login-header {
  text-align: center;
  margin-bottom: 30px;
}

.login-title {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.login-subtitle {
  font-size: 16px;
  color: #606266;
}

.login-options {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.login-actions {
  margin-bottom: 20px;
}

.login-button {
  width: 100%;
  padding: 12px;
  font-size: 16px;
  font-weight: 500;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.login-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);
}

.login-footer {
  text-align: center;
  color: #606266;
}

.login-footer a {
  color: #409EFF;
  text-decoration: none;
  font-weight: 500;
  transition: color 0.3s;
}

.login-footer a:hover {
  color: #66b1ff;
  text-decoration: underline;
}

.default-account-tip {
  margin-top: 20px;
  padding: 15px;
  background-color: #f0f9eb;
  border-radius: 8px;
  color: #67c23a;
  font-size: 14px;
  border-left: 4px solid #67c23a;
  line-height: 1.5;
}

.default-account-tip p {
  margin: 5px 0;
}

.default-account-tip strong {
  color: #529b2e;
  font-weight: 600;
}

/* Element Plus 表单项样式优化 */
:deep(.el-form-item__label) {
  color: #303133;
  font-weight: 500;
  margin-bottom: 8px;
}

:deep(.el-input__wrapper) {
  border-radius: 8px;
  transition: all 0.3s ease;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

:deep(.el-input__wrapper:hover) {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.2);
}

:deep(.el-button--text) {
  color: #409EFF;
  font-size: 14px;
}

:deep(.el-button--text:hover) {
  color: #66b1ff;
}

/* 辅助类 */
.me-1 {
  margin-right: 0.25rem;
}

.me-2 {
  margin-right: 0.5rem;
}

/* 响应式调整 */
@media (max-width: 576px) {
  .login-container {
    padding: 20px 15px;
  }
  
  .login-card {
    padding: 20px;
    margin: 0 10px;
  }
  
  .login-title {
    font-size: 20px;
  }
  
  .login-subtitle {
    font-size: 14px;
  }
  
  .default-account-tip {
    font-size: 13px;
    padding: 12px;
  }
}

@media (max-width: 480px) {
  .login-card {
    padding: 15px;
  }
  
  .login-title {
    font-size: 18px;
  }
  
  .login-options {
    flex-direction: column;
    gap: 10px;
    align-items: flex-start;
  }
}

/* 动画增强 */
@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.animate__animated.animate__fadeIn {
  animation: fadeIn 0.6s ease-out;
}
</style>