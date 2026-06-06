<template>
  <div class="profile-container">
    <!-- 页面头部 -->
    <div class="profile-header animate__animated animate__fadeInDown">
      <div class="header-content">
        <div class="user-avatar-section">
          <div class="user-avatar-large" :style="{ backgroundColor: getAvatarColor(userInfo.username) }">
            {{ getInitials(userInfo.username) }}
          </div>
          <div class="user-info">
            <h1 class="username">{{ userInfo.username }}</h1>
            <p class="user-role">
              <i class="fas fa-crown" v-if="userInfo.role === 'admin'"></i>
              {{ userInfo.role === 'admin' ? '管理员' : '普通用户' }}
            </p>
            <p class="join-date">
              <i class="fas fa-calendar-alt me-2"></i>
              加入时间：{{ formatDate(userInfo.created_at) }}
            </p>
          </div>
        </div>
        
        <!-- 统计卡片 -->
        <div class="stats-cards">
          <div class="stat-card animate__animated animate__fadeInUp animate__delay-1s">
            <div class="stat-icon">
              <i class="fas fa-comments"></i>
            </div>
            <div class="stat-content">
              <div class="stat-number">{{ userStats.totalComments }}</div>
              <div class="stat-label">评论总数</div>
            </div>
          </div>
          
          <div class="stat-card animate__animated animate__fadeInUp animate__delay-2s">
            <div class="stat-icon positive">
              <i class="fas fa-thumbs-up"></i>
            </div>
            <div class="stat-content">
              <div class="stat-number">{{ userStats.positiveComments }}</div>
              <div class="stat-label">正面评论</div>
            </div>
          </div>
          
          <div class="stat-card animate__animated animate__fadeInUp animate__delay-3s">
            <div class="stat-icon negative">
              <i class="fas fa-thumbs-down"></i>
            </div>
            <div class="stat-content">
              <div class="stat-number">{{ userStats.negativeComments }}</div>
              <div class="stat-label">负面评论</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 主要内容区域 -->
    <div class="profile-content">
      <!-- 标签页导航 -->
      <div class="tabs-container animate__animated animate__fadeInUp">
        <div class="tabs-nav">
          <button 
            v-for="tab in tabs" 
            :key="tab.key"
            :class="['tab-button', { active: activeTab === tab.key }]"
            @click="switchTab(tab.key)"
          >
            <i :class="tab.icon"></i>
            {{ tab.label }}
          </button>
        </div>
      </div>

      <!-- 标签页内容 -->
      <div class="tab-content animate__animated animate__fadeIn">
        <!-- 我的评论 -->
        <div v-if="activeTab === 'comments'" class="comments-section">
          <div class="section-header">
            <h2>我的评论</h2>
            <div class="filter-controls">
              <select v-model="commentFilter" @change="filterComments" class="filter-select">
                <option value="all">全部评论</option>
                <option value="positive">正面评论</option>
                <option value="neutral">中性评论</option>
                <option value="negative">负面评论</option>
              </select>
            </div>
          </div>
          
          <div v-if="loading" class="loading-container">
            <div class="loading-spinner"></div>
            <p>加载中...</p>
          </div>
          
          <div v-else-if="filteredComments.length === 0" class="empty-state">
            <i class="fas fa-comment-slash"></i>
            <p>暂无评论</p>
          </div>
          
          <div v-else class="comments-list">
            <div 
              v-for="comment in filteredComments" 
              :key="comment.id"
              class="comment-item animate__animated animate__fadeInUp"
            >
              <div class="comment-header">
                <div class="movie-info">
                  <i class="fas fa-film me-2"></i>
                  <span class="movie-title">{{ comment.movie_title }}</span>
                </div>
                <div class="comment-meta">
                  <span :class="['sentiment-badge', comment.sentiment]">
                    <i :class="getSentimentIcon(comment.sentiment)"></i>
                    {{ getSentimentText(comment.sentiment) }}
                  </span>
                  <span class="comment-date">{{ formatDate(comment.timestamp) }}</span>
                </div>
              </div>
              <div class="comment-content">
                {{ comment.content }}
              </div>
              <div class="comment-actions">
                <button 
                  @click="viewMovie(comment.movie_id)" 
                  class="action-btn view-btn"
                >
                  <i class="fas fa-eye me-1"></i>
                  查看电影
                </button>
              </div>
            </div>
          </div>
          
          <!-- 分页 -->
          <div v-if="pagination.pages > 1" class="pagination-container">
            <button 
              @click="changePage(pagination.page - 1)"
              :disabled="pagination.page <= 1"
              class="page-btn"
            >
              <i class="fas fa-chevron-left"></i>
            </button>
            
            <span class="page-info">
              第 {{ pagination.page }} 页，共 {{ pagination.pages }} 页
            </span>
            
            <button 
              @click="changePage(pagination.page + 1)"
              :disabled="pagination.page >= pagination.pages"
              class="page-btn"
            >
              <i class="fas fa-chevron-right"></i>
            </button>
          </div>
        </div>

        <!-- 情感分析统计 -->
        <div v-if="activeTab === 'analytics'" class="analytics-section">
          <div class="section-header">
            <h2>情感分析统计</h2>
          </div>
          
          <div class="analytics-grid">
            <!-- 情感分布饼图 -->
            <div class="analytics-card">
              <h3>情感分布</h3>
              <div class="sentiment-chart">
                <div class="chart-container">
                  <div class="pie-chart">
                    <div 
                      class="pie-slice positive" 
                      :style="{ 
                        '--percentage': sentimentPercentages.positive,
                        '--rotation': 0 
                      }"
                    ></div>
                    <div 
                      class="pie-slice neutral" 
                      :style="{ 
                        '--percentage': sentimentPercentages.neutral,
                        '--rotation': sentimentPercentages.positive * 3.6 
                      }"
                    ></div>
                    <div 
                      class="pie-slice negative" 
                      :style="{ 
                        '--percentage': sentimentPercentages.negative,
                        '--rotation': (sentimentPercentages.positive + sentimentPercentages.neutral) * 3.6 
                      }"
                    ></div>
                  </div>
                  <div class="chart-center">
                    <div class="total-count">{{ userStats.totalComments }}</div>
                    <div class="total-label">总评论</div>
                  </div>
                </div>
                <div class="chart-legend">
                  <div class="legend-item">
                    <div class="legend-color positive"></div>
                    <span>正面 ({{ sentimentPercentages.positive }}%)</span>
                  </div>
                  <div class="legend-item">
                    <div class="legend-color neutral"></div>
                    <span>中性 ({{ sentimentPercentages.neutral }}%)</span>
                  </div>
                  <div class="legend-item">
                    <div class="legend-color negative"></div>
                    <span>负面 ({{ sentimentPercentages.negative }}%)</span>
                  </div>
                </div>
              </div>
            </div>
            
            <!-- 评论活跃度 -->
            <div class="analytics-card">
              <h3>评论活跃度</h3>
              <div class="activity-stats">
                <div class="activity-item">
                  <div class="activity-label">本周评论</div>
                  <div class="activity-value">{{ userStats.weeklyComments }}</div>
                </div>
                <div class="activity-item">
                  <div class="activity-label">本月评论</div>
                  <div class="activity-value">{{ userStats.monthlyComments }}</div>
                </div>
                <div class="activity-item">
                  <div class="activity-label">平均评论长度</div>
                  <div class="activity-value">{{ userStats.avgCommentLength }} 字</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 账户设置 -->
        <div v-if="activeTab === 'settings'" class="settings-section">
          <div class="section-header">
            <h2>账户设置</h2>
          </div>
          
          <div class="settings-form">
            <div class="form-group">
              <label>用户名</label>
              <input 
                type="text" 
                :value="userInfo.username" 
                readonly 
                class="form-input readonly"
              >
              <small class="form-hint">用户名不可修改</small>
            </div>
            
            <div class="form-group">
              <label>用户角色</label>
              <input 
                type="text" 
                :value="userInfo.role === 'admin' ? '管理员' : '普通用户'" 
                readonly 
                class="form-input readonly"
              >
            </div>
            
            <div class="form-group">
              <label>修改密码</label>
              <button @click="showChangePasswordDialog" class="change-password-btn">
                <i class="fas fa-key me-2"></i>
                修改密码
              </button>
            </div>
            
            <div class="form-group">
              <label>数据导出</label>
              <button @click="exportUserData" class="export-btn" :disabled="exporting">
                <i class="fas fa-download me-2"></i>
                {{ exporting ? '导出中...' : '导出我的数据' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 修改密码对话框 -->
    <div v-if="showPasswordDialog" class="modal-overlay" @click="closePasswordDialog">
      <div class="modal-content" @click.stop>
        <div class="modal-header">
          <h3>修改密码</h3>
          <button @click="closePasswordDialog" class="close-btn">
            <i class="fas fa-times"></i>
          </button>
        </div>
        <div class="modal-body">
          <form @submit.prevent="changePassword">
            <div class="form-group">
              <label>当前密码</label>
              <input 
                type="password" 
                v-model="passwordForm.currentPassword"
                class="form-input"
                required
              >
            </div>
            <div class="form-group">
              <label>新密码</label>
              <input 
                type="password" 
                v-model="passwordForm.newPassword"
                class="form-input"
                required
                minlength="6"
              >
            </div>
            <div class="form-group">
              <label>确认新密码</label>
              <input 
                type="password" 
                v-model="passwordForm.confirmPassword"
                class="form-input"
                required
              >
            </div>
            <div class="form-actions">
              <button type="button" @click="closePasswordDialog" class="cancel-btn">
                取消
              </button>
              <button type="submit" class="submit-btn" :disabled="changingPassword">
                {{ changingPassword ? '修改中...' : '确认修改' }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, reactive, computed, onMounted, watch } from 'vue';
import { useRouter } from 'vue-router';

export default {
  name: 'Profile',
  setup() {
    const router = useRouter();
    
    // 响应式数据
    const loading = ref(true);
    const activeTab = ref('comments');
    const commentFilter = ref('all');
    const showPasswordDialog = ref(false);
    const changingPassword = ref(false);
    const exporting = ref(false);
    
    // 用户信息
    const userInfo = ref({
      id: null,
      username: '',
      role: '',
      created_at: ''
    });
    
    // 用户统计
    const userStats = ref({
      totalComments: 0,
      positiveComments: 0,
      neutralComments: 0,
      negativeComments: 0,
      weeklyComments: 0,
      monthlyComments: 0,
      avgCommentLength: 0
    });
    
    // 评论数据
    const comments = ref([]);
    const pagination = ref({
      page: 1,
      per_page: 10,
      total: 0,
      pages: 0
    });
    
    // 密码修改表单
    const passwordForm = reactive({
      currentPassword: '',
      newPassword: '',
      confirmPassword: ''
    });
    
    // 标签页配置
    const tabs = [
      { key: 'comments', label: '我的评论', icon: 'fas fa-comments' },
      { key: 'analytics', label: '数据统计', icon: 'fas fa-chart-pie' },
      { key: 'settings', label: '账户设置', icon: 'fas fa-cog' }
    ];
    
    // 计算属性
    const filteredComments = computed(() => {
      if (commentFilter.value === 'all') {
        return comments.value;
      }
      return comments.value.filter(comment => comment.sentiment === commentFilter.value);
    });
    
    const sentimentPercentages = computed(() => {
      const total = userStats.value.totalComments;
      if (total === 0) {
        return { positive: 0, neutral: 0, negative: 0 };
      }
      
      return {
        positive: Math.round((userStats.value.positiveComments / total) * 100),
        neutral: Math.round((userStats.value.neutralComments / total) * 100),
        negative: Math.round((userStats.value.negativeComments / total) * 100)
      };
    });
    
    // 方法
    const initUserInfo = () => {
      try {
        const userStr = localStorage.getItem('user');
        if (userStr) {
          const user = JSON.parse(userStr);
          userInfo.value = {
            id: user.id,
            username: user.username,
            role: user.role,
            created_at: user.created_at || new Date().toISOString()
          };
        } else {
          // 用户未登录，重定向到登录页
          router.push('/login');
        }
      } catch (error) {
        console.error('解析用户信息失败:', error);
        router.push('/login');
      }
    };
    
    const fetchUserComments = async (page = 1) => {
      try {
        loading.value = true;
        const token = localStorage.getItem('token');
        const userId = userInfo.value.id;
        
        if (!userId) {
          throw new Error('用户ID不存在');
        }
        
        // 使用专用的用户评论历史接口
        const response = await fetch(`/api/users/${userId}/comments?page=${page}&per_page=${pagination.value.per_page}`, {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        });
        
        if (!response.ok) {
          throw new Error('获取评论失败');
        }
        
        const data = await response.json();
        if (data.success) {
          comments.value = data.comments || [];
          
          // 更新分页信息
          pagination.value = {
            page: data.pagination?.page || page,
            per_page: data.pagination?.per_page || pagination.value.per_page,
            total: data.pagination?.total || comments.value.length,
            pages: data.pagination?.pages || Math.ceil(comments.value.length / pagination.value.per_page)
          };
          
          // 计算统计数据
          calculateUserStats();
        }
      } catch (error) {
        console.error('获取用户评论失败:', error);
        showToast('获取评论失败', 'error');
      } finally {
        loading.value = false;
      }
    };
    
    const calculateUserStats = () => {
      const total = comments.value.length;
      const positive = comments.value.filter(c => c.sentiment === 'positive').length;
      const neutral = comments.value.filter(c => c.sentiment === 'neutral').length;
      const negative = comments.value.filter(c => c.sentiment === 'negative').length;
      
      // 计算平均评论长度
      const totalLength = comments.value.reduce((sum, comment) => sum + comment.content.length, 0);
      const avgLength = total > 0 ? Math.round(totalLength / total) : 0;
      
      // 计算时间范围内的评论数
      const now = new Date();
      const oneWeekAgo = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
      const oneMonthAgo = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
      
      const weeklyComments = comments.value.filter(comment => 
        new Date(comment.timestamp) >= oneWeekAgo
      ).length;
      
      const monthlyComments = comments.value.filter(comment => 
        new Date(comment.timestamp) >= oneMonthAgo
      ).length;
      
      userStats.value = {
        totalComments: total,
        positiveComments: positive,
        neutralComments: neutral,
        negativeComments: negative,
        weeklyComments,
        monthlyComments,
        avgCommentLength: avgLength
      };
    };
    
    const switchTab = (tabKey) => {
      if (activeTab.value !== tabKey) {
        activeTab.value = tabKey;
      }
    };
    
    const filterComments = () => {
      // 过滤逻辑已在计算属性中处理
    };
    
    const changePage = (page) => {
      if (page >= 1 && page <= pagination.value.pages) {
        pagination.value.page = page;
        fetchUserComments(page);
      }
    };
    
    const viewMovie = (movieId) => {
      if (movieId && router.currentRoute.value.path !== `/movie/${movieId}`) {
        router.push(`/movie/${movieId}`).catch(err => {
          if (err.name !== 'NavigationDuplicated') {
            console.error('导航失败:', err);
          }
        });
      }
    };
    
    const showChangePasswordDialog = () => {
      showPasswordDialog.value = true;
      // 重置表单
      passwordForm.currentPassword = '';
      passwordForm.newPassword = '';
      passwordForm.confirmPassword = '';
    };
    
    const closePasswordDialog = () => {
      showPasswordDialog.value = false;
    };
    
    const changePassword = async () => {
      if (passwordForm.newPassword !== passwordForm.confirmPassword) {
        showToast('两次输入的密码不一致', 'error');
        return;
      }
      
      if (passwordForm.newPassword.length < 6) {
        showToast('新密码长度不能少于6个字符', 'error');
        return;
      }
      
      try {
        changingPassword.value = true;
        const token = localStorage.getItem('token');
        
        const response = await fetch('/api/change-password', {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            current_password: passwordForm.currentPassword,
            new_password: passwordForm.newPassword
          })
        });
        
        const data = await response.json();
        
        if (data.success) {
          showToast('密码修改成功', 'success');
          closePasswordDialog();
        } else {
          showToast(data.message || '密码修改失败', 'error');
        }
      } catch (error) {
        console.error('修改密码失败:', error);
        showToast('修改密码失败', 'error');
      } finally {
        changingPassword.value = false;
      }
    };
    
    const exportUserData = async () => {
      try {
        exporting.value = true;
        const token = localStorage.getItem('token');
        
        const response = await fetch('/api/export-user-data', {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });
        
        if (response.ok) {
          const blob = await response.blob();
          const url = window.URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = `${userInfo.value.username}_data.json`;
          document.body.appendChild(a);
          a.click();
          window.URL.revokeObjectURL(url);
          document.body.removeChild(a);
          
          showToast('数据导出成功', 'success');
        } else {
          throw new Error('导出失败');
        }
      } catch (error) {
        console.error('导出用户数据失败:', error);
        showToast('数据导出失败', 'error');
      } finally {
        exporting.value = false;
      }
    };
    
    // 辅助函数
    const getInitials = (name) => {
      return name ? name.charAt(0).toUpperCase() : '?';
    };
    
    const getAvatarColor = (name) => {
      if (!name) return '#757575';
      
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
    
    const formatDate = (dateString) => {
      if (!dateString) return '未知';
      try {
        return new Date(dateString).toLocaleDateString('zh-CN', {
          year: 'numeric',
          month: 'long',
          day: 'numeric'
        });
      } catch {
        return '未知';
      }
    };
    
    const getSentimentIcon = (sentiment) => {
      const icons = {
        positive: 'fas fa-smile',
        neutral: 'fas fa-meh',
        negative: 'fas fa-frown'
      };
      return icons[sentiment] || 'fas fa-question';
    };
    
    const getSentimentText = (sentiment) => {
      const texts = {
        positive: '正面',
        neutral: '中性',
        negative: '负面'
      };
      return texts[sentiment] || '未知';
    };
    
    const showToast = (message, type = 'info') => {
      // 简单的消息提示实现
      const toast = document.createElement('div');
      toast.className = `toast toast-${type} animate__animated animate__fadeInDown`;
      toast.textContent = message;
      toast.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 12px 20px;
        border-radius: 4px;
        color: white;
        z-index: 9999;
        font-size: 14px;
      `;
      
      if (type === 'success') {
        toast.style.backgroundColor = '#4CAF50';
      } else if (type === 'error') {
        toast.style.backgroundColor = '#F44336';
      } else {
        toast.style.backgroundColor = '#2196F3';
      }
      
      document.body.appendChild(toast);
      
      setTimeout(() => {
        toast.classList.add('animate__fadeOutUp');
        setTimeout(() => {
          if (document.body.contains(toast)) {
            document.body.removeChild(toast);
          }
        }, 500);
      }, 3000);
    };
    
    // 生命周期
    onMounted(() => {
      initUserInfo();
      if (userInfo.value.id) {
        fetchUserComments();
      }
    });
    
    // 监听用户信息变化
    watch(() => userInfo.value.id, (newId) => {
      if (newId) {
        fetchUserComments();
      }
    });
    
    return {
      loading,
      activeTab,
      commentFilter,
      showPasswordDialog,
      changingPassword,
      exporting,
      userInfo,
      userStats,
      comments,
      pagination,
      passwordForm,
      tabs,
      filteredComments,
      sentimentPercentages,
      switchTab,
      filterComments,
      changePage,
      viewMovie,
      showChangePasswordDialog,
      closePasswordDialog,
      changePassword,
      exportUserData,
      getInitials,
      getAvatarColor,
      formatDate,
      getSentimentIcon,
      getSentimentText
    };
  }
};
</script>

<style scoped>
@import 'https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css';
@import 'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css';

.profile-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  padding: 20px;
}

.profile-header {
  background: white;
  border-radius: 12px;
  padding: 30px;
  margin-bottom: 30px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 30px;
}

.user-avatar-section {
  display: flex;
  align-items: center;
  gap: 20px;
}

.user-avatar-large {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  display: flex;
  justify-content: center;
  align-items: center;
  color: white;
  font-size: 32px;
  font-weight: bold;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
}

.user-info h1.username {
  margin: 0 0 8px 0;
  font-size: 28px;
  color: #303133;
}

.user-role {
  margin: 0 0 8px 0;
  color: #606266;
  font-size: 16px;
}

.user-role i {
  color: #ffc107;
  margin-right: 5px;
}

.join-date {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.stats-cards {
  display: flex;
  gap: 20px;
}

.stat-card {
  background: white;
  border-radius: 8px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 15px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  min-width: 150px;
}

.stat-icon {
  width: 50px;
  height: 50px;
  border-radius: 50%;
  display: flex;
  justify-content: center;
  align-items: center;
  background: #e3f2fd;
  color: #2196f3;
  font-size: 20px;
}

.stat-icon.positive {
  background: #e8f5e8;
  color: #4caf50;
}

.stat-icon.negative {
  background: #ffebee;
  color: #f44336;
}

.stat-number {
  font-size: 24px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 14px;
  color: #606266;
}

.profile-content {
  background: white;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}

.tabs-container {
  border-bottom: 1px solid #ebeef5;
}

.tabs-nav {
  display: flex;
  padding: 0 30px;
}

.tab-button {
  padding: 15px 20px;
  border: none;
  background: none;
  cursor: pointer;
  font-size: 16px;
  color: #606266;
  border-bottom: 3px solid transparent;
  transition: all 0.3s;
}

.tab-button:hover {
  color: #409eff;
}

.tab-button.active {
  color: #409eff;
  border-bottom-color: #409eff;
}

.tab-button i {
  margin-right: 8px;
}

.tab-content {
  padding: 30px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-header h2 {
  margin: 0;
  color: #303133;
  font-size: 24px;
}

.filter-controls {
  display: flex;
  gap: 10px;
}

.filter-select {
  padding: 8px 12px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  font-size: 14px;
  color: #606266;
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px;
  color: #606266;
}

.loading-spinner {
  width: 40px;
  height: 40px;
  border: 4px solid #f3f4f6;
  border-top: 4px solid #409eff;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 15px;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.empty-state {
  text-align: center;
  padding: 60px 20px;
  color: #909399;
}

.empty-state i {
  font-size: 48px;
  margin-bottom: 15px;
  opacity: 0.5;
}

.comments-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.comment-item {
  background: #f8f9fa;
  border-radius: 8px;
  padding: 20px;
  border-left: 4px solid #409eff;
}

.comment-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.movie-info {
  display: flex;
  align-items: center;
  color: #303133;
  font-weight: 500;
}

.movie-title {
  color: #409eff;
  cursor: pointer;
}

.comment-meta {
  display: flex;
  align-items: center;
  gap: 15px;
}

.sentiment-badge {
  padding: 4px 8px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.sentiment-badge.positive {
  background: #e8f5e8;
  color: #4caf50;
}

.sentiment-badge.neutral {
  background: #fff3e0;
  color: #ff9800;
}

.sentiment-badge.negative {
  background: #ffebee;
  color: #f44336;
}

.comment-date {
  color: #909399;
  font-size: 12px;
}

.comment-content {
  color: #606266;
  line-height: 1.6;
  margin-bottom: 15px;
}

.comment-actions {
  display: flex;
  gap: 10px;
}

.action-btn {
  padding: 6px 12px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.3s;
}

.view-btn {
  background: #e3f2fd;
  color: #2196f3;
}

.view-btn:hover {
  background: #2196f3;
  color: white;
}

.pagination-container {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 15px;
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid #ebeef5;
}

.page-btn {
  padding: 8px 12px;
  border: 1px solid #dcdfe6;
  background: white;
  border-radius: 4px;
  cursor: pointer;
  color: #606266;
  transition: all 0.3s;
}

.page-btn:hover:not(:disabled) {
  background: #409eff;
  color: white;
  border-color: #409eff;
}

.page-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.page-info {
  color: #606266;
  font-size: 14px;
}

.analytics-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 30px;
}

.analytics-card {
  background: #f8f9fa;
  border-radius: 8px;
  padding: 25px;
}

.analytics-card h3 {
  margin: 0 0 20px 0;
  color: #303133;
  font-size: 18px;
}

.sentiment-chart {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
}

.chart-container {
  position: relative;
  width: 200px;
  height: 200px;
}

.pie-chart {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  position: relative;
  overflow: hidden;
}

.pie-slice {
  position: absolute;
  width: 50%;
  height: 50%;
  transform-origin: 100% 100%;
}

.pie-slice.positive {
  background: #4caf50;
  transform: rotate(calc(var(--rotation) * 1deg)) skewY(calc((90 - var(--percentage) * 3.6) * 1deg));
}

.pie-slice.neutral {
  background: #ff9800;
  transform: rotate(calc(var(--rotation) * 1deg)) skewY(calc((90 - var(--percentage) * 3.6) * 1deg));
}

.pie-slice.negative {
  background: #f44336;
  transform: rotate(calc(var(--rotation) * 1deg)) skewY(calc((90 - var(--percentage) * 3.6) * 1deg));
}

.chart-center {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  background: white;
  border-radius: 50%;
  width: 80px;
  height: 80px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
}

.total-count {
  font-size: 24px;
  font-weight: bold;
  color: #303133;
}

.total-label {
  font-size: 12px;
  color: #606266;
}

.chart-legend {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #606266;
}

.legend-color {
  width: 12px;
  height: 12px;
  border-radius: 2px;
}

.legend-color.positive {
  background: #4caf50;
}

.legend-color.neutral {
  background: #ff9800;
}

.legend-color.negative {
  background: #f44336;
}

.activity-stats {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.activity-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px;
  background: white;
  border-radius: 6px;
}

.activity-label {
  color: #606266;
  font-size: 14px;
}

.activity-value {
  font-size: 18px;
  font-weight: bold;
  color: #303133;
}

.settings-form {
  max-width: 500px;
}

.form-group {
  margin-bottom: 25px;
}

.form-group label {
  display: block;
  margin-bottom: 8px;
  color: #303133;
  font-weight: 500;
}

.form-input {
  width: 100%;
  padding: 12px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  font-size: 14px;
  color: #606266;
}

.form-input.readonly {
  background: #f5f7fa;
  cursor: not-allowed;
}

.form-hint {
  display: block;
  margin-top: 5px;
  color: #909399;
  font-size: 12px;
}

.change-password-btn,
.export-btn {
  padding: 10px 20px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.change-password-btn {
  background: #409eff;
  color: white;
}

.change-password-btn:hover {
  background: #337ecc;
}

.export-btn {
  background: #67c23a;
  color: white;
}

.export-btn:hover:not(:disabled) {
  background: #529b2e;
}

.export-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 9999;
}

.modal-content {
  background: white;
  border-radius: 8px;
  width: 90%;
  max-width: 500px;
  max-height: 90vh;
  overflow-y: auto;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 25px;
  border-bottom: 1px solid #ebeef5;
}

.modal-header h3 {
  margin: 0;
  color: #303133;
}

.close-btn {
  background: none;
  border: none;
  font-size: 18px;
  color: #909399;
  cursor: pointer;
  padding: 5px;
}

.close-btn:hover {
  color: #606266;
}

.modal-body {
  padding: 25px;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 25px;
}

.cancel-btn,
.submit-btn {
  padding: 10px 20px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.cancel-btn {
  background: #f5f7fa;
  color: #606266;
}

.cancel-btn:hover {
  background: #e4e7ed;
}

.submit-btn {
  background: #409eff;
  color: white;
}

.submit-btn:hover:not(:disabled) {
  background: #337ecc;
}

.submit-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .profile-container {
    padding: 10px;
  }
  
  .header-content {
    flex-direction: column;
    gap: 20px;
  }
  
  .stats-cards {
    flex-direction: column;
    width: 100%;
  }
  
  .stat-card {
    min-width: auto;
  }
  
  .tabs-nav {
    padding: 0 15px;
    overflow-x: auto;
  }
  
  .tab-content {
    padding: 20px 15px;
  }
  
  .analytics-grid {
    grid-template-columns: 1fr;
    gap: 20px;
  }
  
  .comment-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }
  
  .modal-content {
    width: 95%;
    margin: 10px;
  }
}

@media (max-width: 480px) {
  .user-avatar-section {
    flex-direction: column;
    text-align: center;
  }
  
  .user-avatar-large {
    width: 60px;
    height: 60px;
    font-size: 24px;
  }
  
  .user-info h1.username {
    font-size: 22px;
  }
  
  .tabs-nav {
    flex-wrap: wrap;
  }
  
  .tab-button {
    flex: 1;
    min-width: 120px;
    padding: 12px 15px;
    font-size: 14px;
  }
}
</style>