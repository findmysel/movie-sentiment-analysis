<template>
  <div class="home-container">
    <!-- 高级横幅区域 -->
    <div class="hero-section">
      <div class="hero-background">
        <div class="gradient-overlay"></div>
        <div class="floating-shapes">
          <div class="shape shape-1"></div>
          <div class="shape shape-2"></div>
          <div class="shape shape-3"></div>
        </div>
      </div>
      <div class="hero-content">
        <h1 class="hero-title animate__animated animate__fadeInDown">
          <span class="title-art">Movie Sentiment</span>
          <span class="title-art-sub">Analysis Platform</span>
        </h1>
        <p class="hero-description animate__animated animate__fadeInUp animate__delay-1s">
          智能分析电影评论情感，洞察观众真实反馈
        </p>
        <div class="hero-stats animate__animated animate__fadeInUp animate__delay-2s">
          <div class="stat-item">
            <span class="stat-number">{{ movies.length }}</span>
            <span class="stat-label">部电影</span>
          </div>
          <div class="stat-divider"></div>
          <div class="stat-item">
            <span class="stat-number">{{ totalComments }}</span>
            <span class="stat-label">条评论</span>
          </div>
          <div class="stat-divider"></div>
          <div class="stat-item">
            <span class="stat-number">{{ positiveRate }}%</span>
            <span class="stat-label">好评率</span>
          </div>
        </div>
        <el-button 
          type="primary" 
          size="large" 
          class="hero-button animate__animated animate__fadeInUp animate__delay-3s"
          @click="scrollToMovies"
          round
        >
          <i class="fas fa-compass me-2"></i>开始探索
        </el-button>
      </div>
    </div>

    <!-- 电影列表区域 -->
    <div class="content-section" ref="moviesSection">
      <!-- 热门电影 -->
      <div class="section-container glass-card">
        <div class="section-header">
          <div class="section-title-wrapper">
            <div class="section-icon hot">
              <i class="fas fa-fire"></i>
            </div>
            <div>
              <h2 class="section-title">热门电影</h2>
              <p class="section-subtitle">根据评论数量排序</p>
            </div>
          </div>
          <el-button 
            class="trend-button"
            @click="navigateToTrend"
            round
          >
            <i class="fas fa-chart-line me-1"></i>情感趋势
          </el-button>
        </div>

        <!-- 加载状态 -->
        <div v-if="loading" class="loading-container">
          <div class="loading-spinner">
            <i class="fas fa-spinner fa-spin"></i>
          </div>
          <p class="loading-text">正在加载电影数据...</p>
        </div>

        <!-- 错误提示 -->
        <el-alert
          v-if="error"
          title="获取电影数据失败"
          type="error"
          :description="error"
          show-icon
          :closable="false"
          class="mb-4"
        />

        <!-- 重试按钮 -->
        <div v-if="error" class="retry-container">
          <el-button type="primary" @click="fetchMovies" :loading="loading" round>
            <i class="fas fa-sync-alt me-1"></i> 重试
          </el-button>
        </div>

        <!-- 电影列表 -->
        <el-row :gutter="24" v-if="!loading && !error && paginatedPopularMovies.length > 0">
          <el-col 
            v-for="movie in paginatedPopularMovies" 
            :key="movie.id" 
            :xs="24" 
            :sm="12" 
            :md="8" 
            :lg="6" 
            class="movie-col"
          >
            <MovieCard :movie="movie" />
          </el-col>
        </el-row>

        <!-- 分页控件 -->
        <div v-if="!loading && !error && popularMovies.length > popularPageSize" class="pagination-container">
          <el-pagination
            v-model:current-page="popularCurrentPage"
            :page-size="popularPageSize"
            :total="popularMovies.length"
            layout="prev, pager, next"
            background
            @current-change="handlePopularPageChange"
          />
        </div>

        <!-- 无数据提示 -->
        <el-empty 
          v-if="!loading && !error && popularMovies.length === 0"
          description="暂无电影数据"
        >
          <el-button type="primary" @click="fetchMovies" round>刷新数据</el-button>
        </el-empty>
      </div>

      <!-- 推荐电影 -->
      <div class="section-container glass-card" v-if="!loading && !error">
        <div class="section-header">
          <div class="section-title-wrapper">
            <div class="section-icon recommend">
              <i class="fas fa-star"></i>
            </div>
            <div>
              <h2 class="section-title">推荐电影</h2>
              <p class="section-subtitle">根据好评率排序</p>
            </div>
          </div>
          <el-button 
            class="refresh-button"
            @click="refreshRecommendations"
            :loading="refreshingRecommendations"
            round
          >
            <i class="fas fa-sync me-1"></i>刷新
          </el-button>
        </div>

        <!-- 推荐电影列表 -->
        <el-row :gutter="24" v-if="paginatedRecommendedMovies.length > 0">
          <el-col 
            v-for="movie in paginatedRecommendedMovies" 
            :key="movie.id" 
            :xs="24" 
            :sm="12" 
            :md="8" 
            :lg="6" 
            class="movie-col"
          >
            <MovieCard :movie="movie" />
          </el-col>
        </el-row>

        <!-- 分页控件 -->
        <div v-if="recommendedMovies.length > recommendedPageSize" class="pagination-container">
          <el-pagination
            v-model:current-page="recommendedCurrentPage"
            :page-size="recommendedPageSize"
            :total="recommendedMovies.length"
            layout="prev, pager, next"
            background
            @current-change="handleRecommendedPageChange"
          />
        </div>

        <!-- 无推荐提示 -->
        <el-empty 
          v-if="recommendedMovies.length === 0"
          description="暂无推荐电影"
        >
          <el-button type="primary" @click="refreshRecommendations" round>获取推荐</el-button>
        </el-empty>
      </div>

      <!-- 情感分析统计 -->
      <div class="section-container glass-card sentiment-stats-container" v-if="!loading && !error && movies.length > 0">
        <div class="section-header">
          <div class="section-title-wrapper">
            <div class="section-icon chart">
              <i class="fas fa-chart-pie"></i>
            </div>
            <div>
              <h2 class="section-title">情感分析统计</h2>
              <p class="section-subtitle">全平台评论情感分布</p>
            </div>
          </div>
        </div>
        
        <div class="sentiment-chart-container">
          <div ref="sentimentChart" class="sentiment-chart"></div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, computed, nextTick, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import MovieCard from '../components/MovieCard.vue';
import movieApi from '../api/movie';
import * as echarts from 'echarts';

export default {
  name: 'HomePage',
  components: {
    MovieCard
  },
  setup() {
    const router = useRouter();
    const movies = ref([]);
    const loading = ref(true);
    const error = ref('');
    const refreshingRecommendations = ref(false);
    const moviesSection = ref(null);
    const sentimentChart = ref(null);
    let chartInstance = null;
    let retryCount = 0;
    const maxRetries = 3;

    // 分页相关变量
    const popularCurrentPage = ref(1);
    const popularPageSize = ref(8);
    const recommendedCurrentPage = ref(1);
    const recommendedPageSize = ref(8);

    // 计算总评论数
    const totalComments = computed(() => {
      return movies.value.reduce((sum, movie) => {
        return sum + (movie.sentiment_stats?.total || 0);
      }, 0);
    });

    // 计算好评率
    const positiveRate = computed(() => {
      const total = totalComments.value;
      if (total === 0) return 0;
      const positive = movies.value.reduce((sum, movie) => {
        return sum + (movie.sentiment_stats?.positive || 0);
      }, 0);
      return Math.round((positive / total) * 100);
    });

    // 获取电影数据
    const fetchMovies = async () => {
      loading.value = true;
      error.value = '';
      
      try {
        const timeoutPromise = new Promise((_, reject) => {
          setTimeout(() => reject(new Error('请求超时，请检查网络连接')), 15000);
        });
        
        const response = await Promise.race([
          movieApi.getMovies(),
          timeoutPromise
        ]);
        
        if (!response) {
          throw new Error('获取电影数据失败：服务器未返回数据');
        }
        
        if (!response.success) {
          throw new Error(response.message || '获取电影数据失败：服务器返回错误');
        }
        
        if (!Array.isArray(response.movies)) {
          throw new Error('获取电影数据格式错误：电影列表不是数组');
        }
        
        movies.value = response.movies.map(movie => {
          const validMovie = {
            id: movie.id || 0,
            title: movie.title || '未知电影',
            description: movie.description || '',
            release_date: movie.release_date || '',
            sentiment_stats: {
              positive: 0,
              neutral: 0,
              negative: 0,
              total: 0
            }
          };
          
          if (!movie.poster_url || 
              movie.poster_url.includes('undefined') || 
              movie.poster_url === '') {
            const randomSeed = validMovie.id || Math.floor(Math.random() * 1000);
            validMovie.poster_url = `https://picsum.photos/300/450?random=${randomSeed}`;
          } else {
            validMovie.poster_url = movie.poster_url;
          }
          
          if (movie.sentiment_stats) {
            validMovie.sentiment_stats = {
              positive: parseInt(movie.sentiment_stats.positive) || 0,
              neutral: parseInt(movie.sentiment_stats.neutral) || 0,
              negative: parseInt(movie.sentiment_stats.negative) || 0,
              total: parseInt(movie.sentiment_stats.total) || 0
            };
          }
          
          return validMovie;
        });
        
        retryCount = 0;
        
      } catch (err) {
        console.error('获取电影数据失败:', err);
        
        if (retryCount < maxRetries) {
          retryCount++;
          error.value = `获取电影数据失败 (尝试 ${retryCount}/${maxRetries}): ${err.message || '未知错误'}`;
          
          setTimeout(() => {
            fetchMovies();
          }, 2000 * retryCount);
          
          return;
        }
        
        error.value = `获取电影数据失败: ${err.message || '未知错误'}，请稍后重试`;
      } finally {
        loading.value = false;
      }
    };

    // 热门电影（按评论数量排序）
    const popularMovies = computed(() => {
      if (!movies.value || !Array.isArray(movies.value)) {
        return [];
      }
      
      return [...movies.value]
        .filter(movie => movie && typeof movie === 'object')
        .sort((a, b) => {
          const aTotal = a.sentiment_stats?.total || 0;
          const bTotal = b.sentiment_stats?.total || 0;
          return bTotal - aTotal;
        });
    });

    // 推荐电影（按正面评价比例排序）
    const recommendedMovies = computed(() => {
      if (!movies.value || !Array.isArray(movies.value)) {
        return [];
      }
      
      return [...movies.value]
        .filter(movie => {
          if (!movie || typeof movie !== 'object') return false;
          const total = movie.sentiment_stats?.total || 0;
          return total > 0;
        })
        .sort((a, b) => {
          const aPositive = a.sentiment_stats?.positive || 0;
          const aTotal = a.sentiment_stats?.total || 1;
          const bPositive = b.sentiment_stats?.positive || 0;
          const bTotal = b.sentiment_stats?.total || 1;
          
          return (bPositive / bTotal) - (aPositive / aTotal);
        });
    });

    // 分页后的热门电影
    const paginatedPopularMovies = computed(() => {
      const start = (popularCurrentPage.value - 1) * popularPageSize.value;
      const end = start + popularPageSize.value;
      return popularMovies.value.slice(start, end);
    });

    // 分页后的推荐电影
    const paginatedRecommendedMovies = computed(() => {
      const start = (recommendedCurrentPage.value - 1) * recommendedPageSize.value;
      const end = start + recommendedPageSize.value;
      return recommendedMovies.value.slice(start, end);
    });

    // 热门电影分页变化处理
    const handlePopularPageChange = (page) => {
      popularCurrentPage.value = page;
      if (moviesSection.value) {
        moviesSection.value.scrollIntoView({ behavior: 'smooth' });
      }
    };

    // 推荐电影分页变化处理
    const handleRecommendedPageChange = (page) => {
      recommendedCurrentPage.value = page;
    };

    // 刷新推荐
    const refreshRecommendations = async () => {
      refreshingRecommendations.value = true;
      try {
        await fetchMovies();
      } catch (err) {
        console.error('刷新推荐失败:', err);
      } finally {
        refreshingRecommendations.value = false;
      }
    };

    // 导航到情感趋势页面
    const navigateToTrend = () => {
      router.push('/trend');
    };

    // 滚动到电影区域
    const scrollToMovies = () => {
      if (moviesSection.value) {
        moviesSection.value.scrollIntoView({ behavior: 'smooth' });
      }
    };

    // 初始化情感分析图表
    const initSentimentChart = () => {
      if (!sentimentChart.value) return;
      
      if (chartInstance) {
        chartInstance.dispose();
      }

      try {
        const chartDom = sentimentChart.value;
        let rect = chartDom.getBoundingClientRect();
        
        if (rect.width === 0 || rect.height === 0) {
          chartDom.style.width = '100%';
          chartDom.style.height = '300px';
          chartDom.style.minHeight = '300px';
          chartDom.style.minWidth = '300px';
        }
        
        chartInstance = echarts.init(chartDom);
        
        const sentimentData = movies.value.reduce((acc, movie) => {
          if (movie && movie.sentiment_stats) {
            acc.positive += parseInt(movie.sentiment_stats.positive || 0);
            acc.neutral += parseInt(movie.sentiment_stats.neutral || 0);
            acc.negative += parseInt(movie.sentiment_stats.negative || 0);
          }
          return acc;
        }, { positive: 0, neutral: 0, negative: 0 });
        
        const option = {
          tooltip: {
            trigger: 'item',
            formatter: '{a} <br/>{b}: {c} ({d}%)',
            backgroundColor: 'rgba(255, 255, 255, 0.95)',
            borderColor: '#eee',
            borderWidth: 1,
            textStyle: {
              color: '#333'
            }
          },
          legend: {
            orient: 'horizontal',
            bottom: 'bottom',
            data: ['正面评价', '中性评价', '负面评价'],
            textStyle: {
              fontSize: 14
            }
          },
          series: [
            {
              name: '情感分析',
              type: 'pie',
              radius: ['45%', '75%'],
              avoidLabelOverlap: false,
              itemStyle: {
                borderRadius: 12,
                borderColor: '#fff',
                borderWidth: 3
              },
              label: {
                show: false,
                position: 'center'
              },
              emphasis: {
                label: {
                  show: true,
                  fontSize: '20',
                  fontWeight: 'bold'
                },
                itemStyle: {
                  shadowBlur: 20,
                  shadowOffsetX: 0,
                  shadowColor: 'rgba(0, 0, 0, 0.2)'
                }
              },
              labelLine: {
                show: false
              },
              data: [
                { value: sentimentData.positive, name: '正面评价', itemStyle: { color: '#10b981' } },
                { value: sentimentData.neutral, name: '中性评价', itemStyle: { color: '#f59e0b' } },
                { value: sentimentData.negative, name: '负面评价', itemStyle: { color: '#ef4444' } }
              ]
            }
          ]
        };
        
        chartInstance.setOption(option);
      } catch (err) {
        console.error('初始化图表失败:', err);
      }
    };

    // 窗口大小变化处理函数
    const handleResize = () => {
      if (chartInstance) {
        chartInstance.resize();
      }
    };

    // 组件挂载后执行
    onMounted(async () => {
      await fetchMovies();
      
      nextTick(() => {
        initSentimentChart();
      });
      
      window.addEventListener('resize', handleResize);
    });
    
    // 组件卸载前清理
    onUnmounted(() => {
      window.removeEventListener('resize', handleResize);
      
      if (chartInstance) {
        chartInstance.dispose();
        chartInstance = null;
      }
    });

    return {
      movies,
      loading,
      error,
      popularMovies,
      recommendedMovies,
      paginatedPopularMovies,
      paginatedRecommendedMovies,
      popularCurrentPage,
      popularPageSize,
      recommendedCurrentPage,
      recommendedPageSize,
      handlePopularPageChange,
      handleRecommendedPageChange,
      refreshRecommendations,
      refreshingRecommendations,
      navigateToTrend,
      scrollToMovies,
      moviesSection,
      sentimentChart,
      fetchMovies,
      totalComments,
      positiveRate
    };
  }
};
</script>


<style scoped>
.home-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
}

/* Hero Section */
.hero-section {
  position: relative;
  min-height: 70vh;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.hero-background {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(135deg, #1e3a5f 0%, #0f172a 50%, #1e1b4b 100%);
}

.gradient-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: 
    radial-gradient(ellipse at 20% 50%, rgba(120, 119, 198, 0.3) 0%, transparent 50%),
    radial-gradient(ellipse at 80% 50%, rgba(255, 119, 115, 0.2) 0%, transparent 50%),
    radial-gradient(ellipse at 50% 100%, rgba(59, 130, 246, 0.3) 0%, transparent 50%);
}

.floating-shapes {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  overflow: hidden;
}

.shape {
  position: absolute;
  border-radius: 50%;
  opacity: 0.1;
  animation: float 20s infinite ease-in-out;
}

.shape-1 {
  width: 400px;
  height: 400px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  top: -100px;
  left: -100px;
  animation-delay: 0s;
}

.shape-2 {
  width: 300px;
  height: 300px;
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  bottom: -50px;
  right: -50px;
  animation-delay: -5s;
}

.shape-3 {
  width: 200px;
  height: 200px;
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  animation-delay: -10s;
}

@keyframes float {
  0%, 100% {
    transform: translateY(0) rotate(0deg);
  }
  25% {
    transform: translateY(-20px) rotate(5deg);
  }
  50% {
    transform: translateY(0) rotate(0deg);
  }
  75% {
    transform: translateY(20px) rotate(-5deg);
  }
}

.hero-content {
  position: relative;
  z-index: 1;
  text-align: center;
  padding: 40px 20px;
  max-width: 800px;
}

.hero-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.2);
  padding: 8px 20px;
  border-radius: 50px;
  color: #a5b4fc;
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 24px;
}

.hero-title {
  font-size: 3.5rem;
  font-weight: 800;
  color: white;
  margin-bottom: 16px;
  letter-spacing: -1px;
  text-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
  display: flex;
  flex-direction: column;
  align-items: center;
}

.title-art {
  font-family: 'Playfair Display', 'Georgia', serif;
  font-size: 4rem;
  font-weight: 700;
  font-style: italic;
  background: linear-gradient(135deg, #fff 0%, #a5b4fc 50%, #c4b5fd 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  letter-spacing: 2px;
  line-height: 1.2;
}

.title-art-sub {
  font-family: 'Playfair Display', 'Georgia', serif;
  font-size: 2.5rem;
  font-weight: 400;
  font-style: italic;
  color: rgba(255, 255, 255, 0.9);
  letter-spacing: 8px;
  text-transform: uppercase;
  margin-top: 8px;
}

.hero-description {
  font-size: 1.25rem;
  color: rgba(255, 255, 255, 0.8);
  margin-bottom: 40px;
  line-height: 1.6;
}

.hero-stats {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 30px;
  margin-bottom: 40px;
  flex-wrap: wrap;
}

.stat-item {
  text-align: center;
}

.stat-number {
  display: block;
  font-size: 2.5rem;
  font-weight: 700;
  color: white;
  line-height: 1;
}

.stat-label {
  display: block;
  font-size: 14px;
  color: rgba(255, 255, 255, 0.6);
  margin-top: 8px;
}

.stat-divider {
  width: 1px;
  height: 50px;
  background: rgba(255, 255, 255, 0.2);
}

.hero-button {
  font-size: 1.1rem;
  padding: 16px 40px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  box-shadow: 0 10px 30px rgba(102, 126, 234, 0.4);
  transition: all 0.3s ease;
}

.hero-button:hover {
  transform: translateY(-3px);
  box-shadow: 0 15px 40px rgba(102, 126, 234, 0.5);
}

/* Content Section */
.content-section {
  max-width: 1280px;
  margin: 0 auto;
  padding: 60px 24px 80px;
}

/* Glass Card */
.glass-card {
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(20px);
  border-radius: 24px;
  padding: 32px;
  margin-bottom: 32px;
  box-shadow: 
    0 4px 6px -1px rgba(0, 0, 0, 0.1),
    0 2px 4px -1px rgba(0, 0, 0, 0.06),
    0 20px 50px -12px rgba(0, 0, 0, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.8);
}

/* Section Header */
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 32px;
}

.section-title-wrapper {
  display: flex;
  align-items: center;
  gap: 16px;
}

.section-icon {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  color: white;
}

.section-icon.hot {
  background: linear-gradient(135deg, #f97316 0%, #ea580c 100%);
}

.section-icon.recommend {
  background: linear-gradient(135deg, #eab308 0%, #ca8a04 100%);
}

.section-icon.chart {
  background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%);
}

.section-title {
  font-size: 1.5rem;
  font-weight: 700;
  color: #1e293b;
  margin: 0;
}

.section-subtitle {
  font-size: 14px;
  color: #64748b;
  margin: 4px 0 0 0;
}

.trend-button {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: white;
  border: none;
  padding: 10px 20px;
}

.trend-button:hover {
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
  color: white;
}

.refresh-button {
  background: linear-gradient(135deg, #10b981 0%, #059669 100%);
  color: white;
  border: none;
  padding: 10px 20px;
}

.refresh-button:hover {
  background: linear-gradient(135deg, #059669 0%, #047857 100%);
  color: white;
}

/* Loading */
.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
}

.loading-spinner {
  font-size: 40px;
  color: #667eea;
  margin-bottom: 16px;
}

.loading-text {
  color: #64748b;
  font-size: 16px;
}

.retry-container {
  display: flex;
  justify-content: center;
  margin: 20px 0;
}

/* Movie Grid */
.movie-col {
  margin-bottom: 24px;
}

/* Pagination */
.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 32px;
  padding-top: 24px;
  border-top: 1px solid #e2e8f0;
}

/* Sentiment Chart */
.sentiment-stats-container {
  margin-top: 32px;
}

.sentiment-chart-container {
  display: flex;
  justify-content: center;
}

.sentiment-chart {
  width: 100%;
  height: 400px;
}

/* Responsive */
@media (max-width: 768px) {
  .hero-section {
    min-height: 60vh;
  }
  
  .title-art {
    font-size: 2.5rem;
  }
  
  .title-art-sub {
    font-size: 1.5rem;
    letter-spacing: 4px;
  }
  
  .hero-description {
    font-size: 1rem;
  }
  
  .hero-stats {
    gap: 20px;
  }
  
  .stat-number {
    font-size: 2rem;
  }
  
  .stat-divider {
    height: 40px;
  }
  
  .glass-card {
    padding: 20px;
    border-radius: 16px;
  }
  
  .section-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }
  
  .section-title {
    font-size: 1.25rem;
  }
  
  .sentiment-chart {
    height: 300px;
  }
}

@media (max-width: 480px) {
  .title-art {
    font-size: 2rem;
  }
  
  .title-art-sub {
    font-size: 1.2rem;
    letter-spacing: 3px;
  }
  
  .hero-stats {
    flex-direction: column;
    gap: 16px;
  }
  
  .stat-divider {
    width: 50px;
    height: 1px;
  }
  
  .content-section {
    padding: 40px 16px 60px;
  }
}
</style>
