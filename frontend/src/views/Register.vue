<template>
  <div class="register-container animate__animated animate__fadeIn">
    <div class="register-card">
      <div class="register-header">
        <h2 class="register-title">
          <i class="fas fa-user-plus me-2"></i>用户注册
        </h2>
        <p class="register-subtitle">加入电影情感分析平台，探索更多精彩内容</p>
      </div>
      
      <el-form 
        ref="registerForm" 
        :model="formData" 
        :rules="rules" 
        label-position="top" 
        @submit.prevent="handleRegister"
      >
        <el-form-item label="用户名" prop="username">
          <el-input 
            v-model="formData.username" 
            prefix-icon="User" 
            placeholder="请输入用户名"
            :maxlength="20"
          />
        </el-form-item>
        
        <el-form-item label="密码" prop="password">
          <el-input 
            v-model="formData.password" 
            prefix-icon="Lock" 
            type="password" 
            placeholder="请输入密码"
            show-password
            :maxlength="30"
          />
        </el-form-item>
        
        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input 
            v-model="formData.confirmPassword" 
            prefix-icon="Lock" 
            type="password" 
            placeholder="请再次输入密码"
            show-password
            :maxlength="30"
          />
        </el-form-item>
        
        <div class="form-actions">
          <el-button 
            type="primary" 
            native-type="submit" 
            :loading="loading" 
            :disabled="loading"
            class="register-btn"
          >
            {{ loading ? '注册中...' : '立即注册' }}
          </el-button>
          
          <div class="login-link">
            已有账号？<router-link to="/login">立即登录</router-link>
          </div>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script>
import { ref, reactive, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import axios from 'axios';

export default {
  name: 'RegisterView',
  setup() {
    const router = useRouter();
    const registerForm = ref(null);
    const loading = ref(false);
    
    // 表单数据
    const formData = reactive({
      username: '',
      password: '',
      confirmPassword: ''
    });
    
    // 表单验证规则
    const rules = {
      username: [
        { required: true, message: '请输入用户名', trigger: 'blur' },
        { min: 3, max: 20, message: '用户名长度应为3-20个字符', trigger: 'blur' }
      ],
      password: [
        { required: true, message: '请输入密码', trigger: 'blur' },
        { min: 6, max: 30, message: '密码长度应为6-30个字符', trigger: 'blur' }
      ],
      confirmPassword: [
        { required: true, message: '请再次输入密码', trigger: 'blur' },
        { 
          validator: (rule, value, callback) => {
            if (value !== formData.password) {
              callback(new Error('两次输入的密码不一致'));
            } else {
              callback();
            }
          }, 
          trigger: 'blur' 
        }
      ]
    };
    
    // 处理注册逻辑
    const handleRegister = async () => {
      if (!registerForm.value) return;
      
      try {
        // 表单验证
        await registerForm.value.validate();
        
        // 显示加载状态
        loading.value = true;
        
        // 发送注册请求
        const response = await axios.post('/api/register', {
          username: formData.username,
          password: formData.password
        });
        
        // 处理响应
        if (response.data.success) {
          ElMessage.success({
            message: '注册成功，即将跳转到登录页面',
            duration: 2000
          });
          
          // 延迟跳转到登录页
          setTimeout(() => {
            router.push({
              path: '/login',
              query: { registered: 'true', username: formData.username }
            });
          }, 2000);
        } else {
          ElMessage.error(response.data.message || '注册失败，请重试');
        }
      } catch (error) {
        // 处理错误
        if (error.response && error.response.data) {
          ElMessage.error(error.response.data.message || '注册失败，请重试');
        } else if (error.message) {
          // 表单验证错误
          ElMessage.warning(error.message);
        } else {
          ElMessage.error('注册过程中发生错误，请稍后重试');
        }
        console.error('注册错误:', error);
      } finally {
        // 无论成功失败，都关闭加载状态
        loading.value = false;
      }
    };
    
    // 检查用户是否已登录，如果已登录则重定向到首页
    onMounted(() => {
      const token = localStorage.getItem('token');
      const user = localStorage.getItem('user');
      
      if (token && user) {
        ElMessage.info('您已登录，正在跳转到首页');
        router.push('/');
      }
    });
    
    return {
      registerForm,
      formData,
      rules,
      loading,
      handleRegister
    };
  }
};
</script>

<style scoped>
.register-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: calc(100vh - 200px);
  padding: 40px 20px;
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8f0 100%);
}

.register-card {
  width: 100%;
  max-width: 450px;
  padding: 30px;
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
  background-color: #fff;
  transition: transform 0.3s ease, box-shadow 0.3s ease;
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.register-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.15);
}

.register-header {
  text-align: center;
  margin-bottom: 30px;
}

.register-title {
  font-size: 24px;
  color: #303133;
  margin-bottom: 10px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
}

.register-subtitle {
  font-size: 14px;
  color: #909399;
  line-height: 1.5;
}

.form-actions {
  margin-top: 30px;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.register-btn {
  width: 100%;
  padding: 12px 0;
  font-size: 16px;
  font-weight: 500;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.register-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);
}

.login-link {
  margin-top: 20px;
  font-size: 14px;
  color: #606266;
  text-align: center;
}

.login-link a {
  color: #409EFF;
  text-decoration: none;
  font-weight: 500;
  transition: color 0.3s;
}

.login-link a:hover {
  color: #66b1ff;
  text-decoration: underline;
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

/* 辅助类 */
.me-2 {
  margin-right: 0.5rem;
}

/* 响应式调整 */
@media (max-width: 576px) {
  .register-container {
    padding: 20px 15px;
  }
  
  .register-card {
    padding: 20px;
    margin: 0 10px;
  }
  
  .register-title {
    font-size: 20px;
  }
  
  .register-subtitle {
    font-size: 13px;
  }
}

@media (max-width: 480px) {
  .register-card {
    padding: 15px;
  }
  
  .register-title {
    font-size: 18px;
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