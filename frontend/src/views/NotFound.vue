<template>
  <div class="not-found-container">
    <!-- 背景动画 -->
    <div class="background-animation">
      <div class="floating-element" v-for="n in 6" :key="n" 
           :style="{ 
             animationDelay: `${n * 0.5}s`,
             left: `${Math.random() * 100}%`,
             top: `${Math.random() * 100}%`
           }">
        🎬
      </div>
    </div>
    
    <!-- 主内容区域 -->
    <div class="content-wrapper animate__animated animate__fadeInUp">
      <!-- 404图标和文字 -->
      <div class="error-section">
        <div class="error-code animate__animated animate__bounceIn animate__delay-1s">
          404
        </div>
        <div class="error-icon animate__animated animate__pulse animate__infinite">
          🎭
        </div>
        <h1 class="error-title animate__animated animate__fadeInUp animate__delay-2s">
          页面走丢了
        </h1>
        <p class="error-description animate__animated animate__fadeInUp animate__delay-3s">
          抱歉，您访问的页面不存在或已被移除。<br>
          让我们帮您找到正确的方向吧！
        </p>
      </div>
      
      <!-- 操作按钮区域 -->
      <div class="action-section animate__animated animate__fadeInUp animate__delay-4s">
        <el-button 
          type="primary" 
          size="large" 
          @click="goHome"
          class="action-btn primary-btn"
        >
          <i class="fas fa-home me-2"></i>
          返回首页
        </el-button>
        
        <el-button 
          type="default" 
          size="large" 
          @click="goBack"
          class="action-btn secondary-btn"
        >
          <i class="fas fa-arrow-left me-2"></i>
          返回上页
        </el-button>
        
        <el-button 
          type="success" 
          size="large" 
          @click="searchMovies"
          class="action-btn success-btn"
        >
          <i class="fas fa-search me-2"></i>
          搜索电影
        </el-button>
      </div>
      
      <!-- 推荐内容区域 -->
      <div class="recommendation-section animate__animated animate__fadeInUp animate__delay-5s">
        <h3 class="recommendation-title">
          <i class="fas fa-star me-2"></i>
          推荐内容
        </h3>
        <div class="recommendation-grid">
          <div 
            v-for="item in recommendations" 
            :key="item.id"
            class="recommendation-card animate__animated animate__fadeInUp"
            :style="{ animationDelay: `${item.id * 0.2}s` }"
            @click="navigateToRecommendation(item)"
          >
            <div class="card-icon">{{ item.icon }}</div>
            <h4 class="card-title">{{ item.title }}</h4>
            <p class="card-description">{{ item.description }}</p>
          </div>
        </div>
      </div>
      
      <!-- 帮助信息 -->
      <div class="help-section animate__animated animate__fadeInUp animate__delay-6s">
        <el-collapse v-model="activeHelp" class="help-collapse">
          <el-collapse-item title="常见问题" name="faq">
            <div class="help-content">
              <div class="help-item">
                <strong>Q: 为什么会出现404错误？</strong>
                <p>A: 可能是链接地址错误、页面已被删除或服务器配置问题。</p>
              </div>
              <div class="help-item">
                <strong>Q: 如何找到我需要的内容？</strong>
                <p>A: 您可以返回首页浏览电影列表，或使用搜索功能查找特定内容。</p>
              </div>
              <div class="help-item">
                <strong>Q: 遇到技术问题怎么办？</strong>
                <p>A: 请尝试刷新页面，或联系我们的技术支持团队。</p>
              </div>
            </div>
          </el-collapse-item>
        </el-collapse>
      </div>
    </div>
    
    <!-- 页脚信息 -->
    <div class="footer-info animate__animated animate__fadeIn animate__delay-7s">
      <p>如果问题持续存在，请联系我们：
        <a href="mailto:support@movie-sentiment.com" class="contact-link">
          <i class="fas fa-envelope me-1"></i>
          support@movie-sentiment.com
        </a>
      </p>
    </div>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';

export default {
  name: 'NotFound',
  setup() {
    const router = useRouter();
    const activeHelp = ref([]);
    
    // 推荐内容数据
    const recommendations = ref([
      {
        id: 1,
        icon: '🏠',
        title: '首页',
        description: '浏览最新的电影和评论',
        path: '/'
      },
      {
        id: 2,
        icon: '🎬',
        title: '热门电影',
        description: '查看当前热门电影列表',
        path: '/'
      },
      {
        id: 3,
        icon: '📊',
        title: '情感分析',
        description: '体验智能情感分析功能',
        path: '/'
      },
      {
        id: 4,
        icon: '👥',
        title: '用户中心',
        description: '管理您的账户和设置',
        path: '/login'
      }
    ]);
    
    // 返回首页
    const goHome = () => {
      try {
        router.push('/');
        ElMessage.success('正在返回首页...');
      } catch (error) {
        console.error('导航到首页失败:', error);
        ElMessage.error('导航失败，请稍后重试');
      }
    };
    
    // 返回上一页
    const goBack = () => {
      try {
        // 检查是否有历史记录
        if (window.history.length > 1) {
          router.go(-1);
          ElMessage.success('正在返回上一页...');
        } else {
          // 如果没有历史记录，跳转到首页
          router.push('/');
          ElMessage.info('没有上一页记录，返回首页');
        }
      } catch (error) {
        console.error('返回上一页失败:', error);
        // 降级处理：直接跳转到首页
        router.push('/');
        ElMessage.warning('返回失败，已跳转到首页');
      }
    };
    
    // 搜索电影
    const searchMovies = () => {
      try {
        router.push('/');
        ElMessage.success('正在跳转到搜索页面...');
      } catch (error) {
        console.error('跳转到搜索页面失败:', error);
        ElMessage.error('跳转失败，请稍后重试');
      }
    };
    
    // 导航到推荐内容
    const navigateToRecommendation = (item) => {
      try {
        if (item.path) {
          router.push(item.path);
          ElMessage.success(`正在跳转到${item.title}...`);
        }
      } catch (error) {
        console.error('导航到推荐内容失败:', error);
        ElMessage.error('导航失败，请稍后重试');
      }
    };
    
    // 组件挂载时的处理
    onMounted(() => {
      try {
        // 记录404访问日志
        const currentPath = window.location.hash || window.location.pathname;
        console.warn(`404页面访问: ${currentPath}`);
        
        // 可以在这里添加错误上报逻辑
        if (typeof fetch !== 'undefined') {
          fetch('/logs', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({
              error: `404 Page Not Found: ${currentPath}`,
              url: window.location.href,
              timestamp: new Date().toISOString()
            })
          }).catch(err => {
            console.error('404错误上报失败:', err);
          });
        }
        
        // 设置页面标题
        document.title = '页面未找到 - 电影情感分析系统';
        
      } catch (error) {
        console.error('NotFound组件初始化失败:', error);
      }
    });
    
    return {
      activeHelp,
      recommendations,
      goHome,
      goBack,
      searchMovies,
      navigateToRecommendation
    };
  }
};
</script>

<style scoped>
/* 导入动画和图标库 */
@import 'https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css';
@import 'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css';

.not-found-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 20px;
  position: relative;
  overflow: hidden;
}

/* 背景动画 */
.background-animation {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 1;
}

.floating-element {
  position: absolute;
  font-size: 2rem;
  opacity: 0.1;
  animation: float 6s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0px) rotate(0deg); }
  50% { transform: translateY(-20px) rotate(180deg); }
}

/* 主内容区域 */
.content-wrapper {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 20px;
  padding: 40px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
  backdrop-filter: blur(10px);
  max-width: 800px;
  width: 100%;
  text-align: center;
  position: relative;
  z-index: 2;
}

/* 错误信息区域 */
.error-section {
  margin-bottom: 40px;
}

.error-code {
  font-size: 8rem;
  font-weight: bold;
  color: #667eea;
  text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.1);
  margin-bottom: 20px;
  line-height: 1;
}

.error-icon {
  font-size: 4rem;
  margin-bottom: 20px;
  display: block;
}

.error-title {
  font-size: 2.5rem;
  color: #333;
  margin-bottom: 20px;
  font-weight: 600;
}

.error-description {
  font-size: 1.2rem;
  color: #666;
  line-height: 1.6;
  margin-bottom: 0;
}

/* 操作按钮区域 */
.action-section {
  margin-bottom: 40px;
  display: flex;
  flex-wrap: wrap;
  gap: 15px;
  justify-content: center;
}

.action-btn {
  border-radius: 25px;
  padding: 12px 30px;
  font-weight: 600;
  transition: all 0.3s ease;
  border: none;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
}

.action-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
}

.primary-btn {
  background: linear-gradient(45deg, #667eea, #764ba2);
  color: white;
}

.secondary-btn {
  background: linear-gradient(45deg, #f093fb, #f5576c);
  color: white;
}

.success-btn {
  background: linear-gradient(45deg, #4facfe, #00f2fe);
  color: white;
}

/* 推荐内容区域 */
.recommendation-section {
  margin-bottom: 40px;
}

.recommendation-title {
  font-size: 1.5rem;
  color: #333;
  margin-bottom: 25px;
  font-weight: 600;
}

.recommendation-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 20px;
  margin-bottom: 20px;
}

.recommendation-card {
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  border-radius: 15px;
  padding: 25px 20px;
  cursor: pointer;
  transition: all 0.3s ease;
  border: 2px solid transparent;
}

.recommendation-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.15);
  border-color: #667eea;
}

.card-icon {
  font-size: 2.5rem;
  margin-bottom: 15px;
}

.card-title {
  font-size: 1.2rem;
  color: #333;
  margin-bottom: 10px;
  font-weight: 600;
}

.card-description {
  font-size: 0.9rem;
  color: #666;
  line-height: 1.4;
  margin: 0;
}

/* 帮助信息区域 */
.help-section {
  margin-bottom: 30px;
}

.help-collapse {
  text-align: left;
  background: transparent;
  border: none;
}

.help-content {
  padding: 20px 0;
}

.help-item {
  margin-bottom: 20px;
  padding: 15px;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 10px;
  border-left: 4px solid #667eea;
}

.help-item strong {
  color: #333;
  display: block;
  margin-bottom: 8px;
  font-size: 1.1rem;
}

.help-item p {
  color: #666;
  margin: 0;
  line-height: 1.5;
}

/* 页脚信息 */
.footer-info {
  position: absolute;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  color: rgba(255, 255, 255, 0.8);
  font-size: 0.9rem;
  z-index: 2;
}

.contact-link {
  color: rgba(255, 255, 255, 0.9);
  text-decoration: none;
  transition: color 0.3s ease;
}

.contact-link:hover {
  color: #fff;
  text-decoration: underline;
}

/* 辅助类 */
.me-1 {
  margin-right: 0.25rem;
}

.me-2 {
  margin-right: 0.5rem;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .content-wrapper {
    padding: 30px 20px;
    margin: 20px;
  }
  
  .error-code {
    font-size: 6rem;
  }
  
  .error-title {
    font-size: 2rem;
  }
  
  .error-description {
    font-size: 1rem;
  }
  
  .action-section {
    flex-direction: column;
    align-items: center;
  }
  
  .action-btn {
    width: 100%;
    max-width: 300px;
  }
  
  .recommendation-grid {
    grid-template-columns: 1fr;
  }
  
  .footer-info {
    position: relative;
    bottom: auto;
    left: auto;
    transform: none;
    margin-top: 20px;
    text-align: center;
  }
}

@media (max-width: 480px) {
  .error-code {
    font-size: 4rem;
  }
  
  .error-title {
    font-size: 1.5rem;
  }
  
  .content-wrapper {
    padding: 20px 15px;
  }
}

/* 动画优化 */
@media (prefers-reduced-motion: reduce) {
  .floating-element,
  .animate__animated {
    animation: none;
  }
  
  .action-btn:hover,
  .recommendation-card:hover {
    transform: none;
  }
}
</style>