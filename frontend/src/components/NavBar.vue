<template>
  <div class="navbar-container">
    <!-- 顶部导航栏 -->
    <el-menu
      :default-active="activeIndex"
      mode="horizontal"
      router
      class="main-navbar"
      :ellipsis="false"
      @select="handleSelect"
    >
      <!-- Logo区域 -->
      <div class="logo-container">
        <router-link to="/" class="logo-link">
          <div class="logo-content">
            <i class="fas fa-film logo-icon"></i>
            <span class="logo-text">电影评论情感分析</span>
          </div>
        </router-link>
      </div>

      <!-- 导航链接 -->
      <div class="flex-grow"></div>
      <el-menu-item index="/" class="animate__animated animate__fadeIn">
        <i class="fas fa-home"></i> 首页
      </el-menu-item>
      <el-menu-item index="/trend" class="animate__animated animate__fadeIn animate__delay-1s">
        <i class="fas fa-chart-line"></i> 情感趋势
      </el-menu-item>
      
      <!-- 管理员菜单 -->
      <el-sub-menu 
        v-if="isAdmin" 
        index="/admin" 
        class="animate__animated animate__fadeIn animate__delay-2s"
      >
        <template #title>
          <i class="fas fa-shield-alt"></i> 管理后台
        </template>
        <el-menu-item @click="navigateToAdmin('comments')">
          <i class="fas fa-comments"></i> 评论管理
        </el-menu-item>
        <el-menu-item @click="navigateToAdmin('users')">
          <i class="fas fa-users"></i> 用户管理
        </el-menu-item>
        <el-menu-item @click="navigateToAdmin('models')">
          <i class="fas fa-brain"></i> 模型配置
        </el-menu-item>
        <el-menu-item @click="navigateToAdmin('crawler')">
          <i class="fas fa-spider"></i> 爬虫任务
        </el-menu-item>
      </el-sub-menu>

      <!-- 用户菜单 -->
      <div class="user-menu">
        <template v-if="isLoggedIn">
          <el-dropdown trigger="click" @command="handleCommand">
            <div class="user-avatar-container">
              <div class="user-avatar" :style="{ backgroundColor: getAvatarColor(currentUser.username) }">
                {{ getInitials(currentUser.username) }}
              </div>
              <span class="username-text">{{ currentUser.username }}</span>
              <i class="el-icon-arrow-down"></i>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <i class="fas fa-user me-2"></i> 个人中心
                </el-dropdown-item>
                <el-dropdown-item command="logout">
                  <i class="fas fa-sign-out-alt me-2"></i> 退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
        <template v-else>
          <div class="auth-buttons">
            <el-button 
              type="text" 
              @click="navigateTo('/login')"
              class="animate__animated animate__fadeIn"
            >
              <i class="fas fa-sign-in-alt me-1"></i> 登录
            </el-button>
            <el-button 
              type="primary" 
              @click="navigateTo('/register')"
              class="animate__animated animate__fadeIn animate__delay-1s"
            >
              <i class="fas fa-user-plus me-1"></i> 注册
            </el-button>
          </div>
        </template>
      </div>
    </el-menu>

    <!-- 移动端侧边菜单 -->
    <div class="mobile-menu-container">
      <el-button 
        class="mobile-menu-button" 
        @click="mobileMenuVisible = true"
        type="text"
      >
        <i class="fas fa-bars"></i>
      </el-button>
      
      <el-drawer
        v-model="mobileMenuVisible"
        title="菜单"
        direction="rtl"
        size="70%"
      >
        <div class="mobile-menu-content">
          <div class="mobile-user-info" v-if="isLoggedIn">
            <div class="user-avatar" :style="{ backgroundColor: getAvatarColor(currentUser.username) }">
              {{ getInitials(currentUser.username) }}
            </div>
            <div class="mobile-username">{{ currentUser.username }}</div>
          </div>
          
          <div class="mobile-menu-items">
            <div class="mobile-menu-item" @click="navigateAndClose('/')">
              <i class="fas fa-home"></i> 首页
            </div>
            <div class="mobile-menu-item" @click="navigateAndClose('/trend')">
              <i class="fas fa-chart-line"></i> 情感趋势
            </div>
            
            <!-- 管理员菜单项 -->
            <template v-if="isAdmin">
              <div class="mobile-menu-section">管理功能</div>
              <div class="mobile-menu-item" @click="navigateToAdminAndClose('comments')">
                <i class="fas fa-comments"></i> 评论管理
              </div>
              <div class="mobile-menu-item" @click="navigateToAdminAndClose('users')">
                <i class="fas fa-users"></i> 用户管理
              </div>
              <div class="mobile-menu-item" @click="navigateToAdminAndClose('models')">
                <i class="fas fa-brain"></i> 模型配置
              </div>
              <div class="mobile-menu-item" @click="navigateToAdminAndClose('crawler')">
                <i class="fas fa-spider"></i> 爬虫任务
              </div>
            </template>
            
            <div class="mobile-menu-section">账户</div>
            <template v-if="isLoggedIn">
              <div class="mobile-menu-item" @click="navigateAndClose('/profile')">
                <i class="fas fa-user"></i> 个人中心
              </div>
              <div class="mobile-menu-item" @click="handleLogout">
                <i class="fas fa-sign-out-alt"></i> 退出登录
              </div>
            </template>
            <template v-else>
              <div class="mobile-menu-item" @click="navigateAndClose('/login')">
                <i class="fas fa-sign-in-alt"></i> 登录
              </div>
              <div class="mobile-menu-item" @click="navigateAndClose('/register')">
                <i class="fas fa-user-plus"></i> 注册
              </div>
            </template>
          </div>
        </div>
      </el-drawer>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, watch, onUnmounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { ElMessage, ElMessageBox } from 'element-plus';

export default {
  name: 'NavBar',
  setup() {
    const router = useRouter();
    const route = useRoute();
    
    // 状态变量
    const activeIndex = ref('/');
    const mobileMenuVisible = ref(false);
    const authKey = ref(0);  // 用于强制更新登录状态
    
    // 计算属性：检查用户是否已登录
    const isLoggedIn = computed(() => {
      // 依赖 authKey 来触发重新计算
      const _ = authKey.value;
      return !!localStorage.getItem('token');
    });
    
    // 计算属性：获取当前用户信息
    const currentUser = computed(() => {
      // 依赖 authKey 来触发重新计算
      const _ = authKey.value;
      const userStr = localStorage.getItem('user');
      return userStr ? JSON.parse(userStr) : { username: '', role: '' };
    });
    
    // 计算属性：检查用户是否是管理员
    const isAdmin = computed(() => {
      return isLoggedIn.value && currentUser.value.role === 'admin';
    });
    
    // 刷新登录状态
    const refreshAuthState = () => {
      authKey.value++;
    };
    
    // 方法：导航菜单选择处理
    const handleSelect = (key) => {
      activeIndex.value = key;
    };
    
    // 方法：下拉菜单命令处理
    const handleCommand = (command) => {
      if (command === 'logout') {
        handleLogout();
      } else if (command === 'profile') {
        router.push('/profile');
      }
    };
    
    // 方法：处理退出登录
    const handleLogout = () => {
      // 先关闭移动端菜单
      mobileMenuVisible.value = false;
      
      ElMessageBox.confirm(
        '确定要退出登录吗？',
        '提示',
        {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        }
      ).then(() => {
        // 清除本地存储的用户信息和令牌
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        
        // 触发 storage 事件通知其他组件
        window.dispatchEvent(new StorageEvent('storage', {
          key: 'token',
          newValue: null
        }));
        
        // 刷新登录状态
        refreshAuthState();
        
        // 显示退出成功消息
        ElMessage({
          type: 'success',
          message: '退出登录成功'
        });
        
        // 重定向到首页
        router.push('/');
      }).catch(() => {
        // 取消退出
      });
    };
    
    // 方法：导航到指定路由
    const navigateTo = (path) => {
      // 防循环机制：检查当前路径
      if (route.path === path) {
        return;
      }
      router.push(path).catch(err => {
        // 忽略导航重复错误
        if (err.name !== 'NavigationDuplicated') {
          console.error('导航失败:', err);
        }
      });
    };
    
    // 方法：导航到管理页面指定标签页
    const navigateToAdmin = (tab) => {
      // 防循环机制：检查当前路径和参数
      if (route.path === '/admin' && route.query.tab === tab) {
        return;
      }
      router.push({
        path: '/admin',
        query: { tab }
      }).catch(err => {
        // 忽略导航重复错误
        if (err.name !== 'NavigationDuplicated') {
          console.error('导航到管理页面失败:', err);
        }
      });
    };
    
    // 方法：导航并关闭移动菜单
    const navigateAndClose = (path) => {
      // 防循环机制：检查当前路径
      if (route.path === path) {
        mobileMenuVisible.value = false;
        return;
      }
      router.push(path).then(() => {
        mobileMenuVisible.value = false;
      }).catch(err => {
        // 忽略导航重复错误
        if (err.name !== 'NavigationDuplicated') {
          console.error('导航失败:', err);
        }
        mobileMenuVisible.value = false;
      });
    };
    
    // 方法：导航到管理页面并关闭移动菜单
    const navigateToAdminAndClose = (tab) => {
      // 防循环机制：检查当前路径和参数
      if (route.path === '/admin' && route.query.tab === tab) {
        mobileMenuVisible.value = false;
        return;
      }
      router.push({
        path: '/admin',
        query: { tab }
      }).then(() => {
        mobileMenuVisible.value = false;
      }).catch(err => {
        // 忽略导航重复错误
        if (err.name !== 'NavigationDuplicated') {
          console.error('导航到管理页面失败:', err);
        }
        mobileMenuVisible.value = false;
      });
    };
    
    // 辅助函数：获取用户名首字母
    const getInitials = (name) => {
      return name ? name.charAt(0).toUpperCase() : '?';
    };
    
    // 辅助函数：根据用户名生成头像颜色
    const getAvatarColor = (name) => {
      if (!name) return '#757575';
      
      // 简单的哈希函数生成颜色
      let hash = 0;
      for (let i = 0; i < name.length; i++) {
        hash = name.charCodeAt(i) + ((hash << 5) - hash);
      }
      
      const colors = [
        '#4CAF50', '#2196F3', '#9C27B0', '#FF9800', '#795548',
        '#3F51B5', '#F44336', '#009688', '#673AB7', '#FFC107'
      ];
      
      return colors[Math.abs(hash) % colors.length];
    };
    
    // 监听路由变化，更新活动菜单项
    watch(() => route.path, (newPath) => {
      // 处理子路由，只取主路径
      if (newPath.startsWith('/admin')) {
        activeIndex.value = '/admin';
      } else {
        activeIndex.value = newPath;
      }
      // 路由变化时刷新登录状态
      refreshAuthState();
    }, { immediate: true });
    
    // 监听 storage 事件（其他标签页的登录/登出）
    const handleStorageChange = (event) => {
      if (event.key === 'token' || event.key === 'user') {
        refreshAuthState();
      }
    };
    
    // 组件挂载时
    onMounted(() => {
      // 初始化活动菜单项
      if (route.path.startsWith('/admin')) {
        activeIndex.value = '/admin';
      } else {
        activeIndex.value = route.path;
      }
      
      // 监听 storage 变化
      window.addEventListener('storage', handleStorageChange);
      
      // 初始刷新登录状态
      refreshAuthState();
    });
    
    // 组件卸载时
    onUnmounted(() => {
      window.removeEventListener('storage', handleStorageChange);
    });
    
    return {
      activeIndex,
      mobileMenuVisible,
      isLoggedIn,
      currentUser,
      isAdmin,
      handleSelect,
      handleCommand,
      handleLogout,
      navigateTo,
      navigateToAdmin,
      navigateAndClose,
      navigateToAdminAndClose,
      getInitials,
      getAvatarColor
    };
  }
};
</script>

<style scoped>
.navbar-container {
  position: sticky;
  top: 0;
  z-index: 1000;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.main-navbar {
  display: flex;
  align-items: center;
  padding: 0 20px;
  background-color: #ffffff;
}

.logo-container {
  height: 60px;
  display: flex;
  align-items: center;
  margin-right: 20px;
}

.logo-link {
  text-decoration: none;
  color: inherit;
}

.logo-content {
  display: flex;
  align-items: center;
}

.logo-icon {
  font-size: 24px;
  color: #ffc107;
  margin-right: 10px;
}

.logo-text {
  font-size: 18px;
  font-weight: bold;
  color: #303133;
}

.flex-grow {
  flex-grow: 1;
}

.user-menu {
  margin-left: 20px;
  display: flex;
  align-items: center;
}

.user-avatar-container {
  display: flex;
  align-items: center;
  cursor: pointer;
  padding: 5px 10px;
  border-radius: 20px;
  transition: background-color 0.3s;
}

.user-avatar-container:hover {
  background-color: #f5f7fa;
}

.user-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  justify-content: center;
  align-items: center;
  color: white;
  font-weight: bold;
  margin-right: 10px;
}

.username-text {
  margin-right: 5px;
  font-size: 14px;
}

.auth-buttons {
  display: flex;
  gap: 10px;
}

/* 移动端菜单样式 */
.mobile-menu-container {
  display: none;
}

.mobile-menu-button {
  font-size: 20px;
}

.mobile-menu-content {
  padding: 20px 0;
}

.mobile-user-info {
  display: flex;
  align-items: center;
  padding: 0 20px 20px;
  border-bottom: 1px solid #ebeef5;
  margin-bottom: 20px;
}

.mobile-username {
  margin-left: 15px;
  font-weight: bold;
  font-size: 16px;
}

.mobile-menu-items {
  padding: 0 10px;
}

.mobile-menu-item {
  padding: 15px 10px;
  display: flex;
  align-items: center;
  cursor: pointer;
  border-radius: 5px;
  transition: background-color 0.3s;
}

.mobile-menu-item:hover {
  background-color: #f5f7fa;
}

.mobile-menu-item i {
  margin-right: 10px;
  width: 20px;
  text-align: center;
}

.mobile-menu-section {
  padding: 10px;
  font-size: 12px;
  color: #909399;
  margin-top: 10px;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .main-navbar {
    padding: 0 10px;
  }
  
  .logo-text {
    display: none;
  }
  
  .el-menu-item, .el-sub-menu {
    display: none;
  }
  
  .user-menu {
    display: none;
  }
  
  .mobile-menu-container {
    display: block;
    position: absolute;
    right: 10px;
    top: 10px;
  }
}
</style>