<template>
  <div class="movie-detail-container">
    <!-- 加载状态 -->
    <div v-if="loading" class="loading-container animate__animated animate__fadeIn">
      <el-skeleton :rows="10" animated />
    </div>
    
    <!-- 错误提示 -->
    <el-alert
      v-if="error"
      :title="error"
      type="error"
      :closable="false"
      show-icon
      class="mb-4 animate__animated animate__shakeX"
    />
    
    <!-- 电影详情内容 -->
    <div v-if="!loading && movie" class="movie-content animate__animated animate__fadeIn">
      <!-- 电影基本信息 -->
      <el-row :gutter="20" class="movie-header">
        <el-col :xs="24" :sm="8" :md="6" class="poster-container">
          <div class="poster-wrapper animate__animated animate__fadeInLeft">
            <img :src="movie.poster_url" :alt="movie.title" class="movie-poster" />
          </div>
        </el-col>
        
        <el-col :xs="24" :sm="16" :md="18" class="movie-info">
          <div class="animate__animated animate__fadeInRight">
            <h1 class="movie-title">{{ movie.title }}</h1>
            
            <div class="movie-meta">
              <span class="release-date">
                <i class="fas fa-calendar-alt"></i> 
                上映日期: {{ formatDate(movie.release_date) }}
              </span>
            </div>
            
            <div class="movie-description mt-3">
              <p>{{ movie.description }}</p>
            </div>
            
            <!-- 情感分析统计卡片 -->
            <el-card class="sentiment-stats-card mt-4">
              <template #header>
                <div class="card-header">
                  <span><i class="fas fa-chart-pie me-2"></i>评论情感分析</span>
                </div>
              </template>
              
              <div class="sentiment-stats">
                <el-row :gutter="20">
                  <el-col :span="8">
                    <div class="stat-item positive">
                      <div class="stat-icon"><i class="fas fa-smile"></i></div>
                      <div class="stat-value">{{ sentimentStats.positive || 0 }}</div>
                      <div class="stat-label">正面评价</div>
                    </div>
                  </el-col>
                  
                  <el-col :span="8">
                    <div class="stat-item neutral">
                      <div class="stat-icon"><i class="fas fa-meh"></i></div>
                      <div class="stat-value">{{ sentimentStats.neutral || 0 }}</div>
                      <div class="stat-label">中性评价</div>
                    </div>
                  </el-col>
                  
                  <el-col :span="8">
                    <div class="stat-item negative">
                      <div class="stat-icon"><i class="fas fa-frown"></i></div>
                      <div class="stat-value">{{ sentimentStats.negative || 0 }}</div>
                      <div class="stat-label">负面评价</div>
                    </div>
                  </el-col>
                </el-row>
                
                <!-- 情感分布饼图 -->
                <div class="sentiment-chart-container mt-4" v-if="sentimentStats.total > 0">
                  <div ref="sentimentChartRef" class="sentiment-chart"></div>
                </div>
                
                <!-- 无评论提示 -->
                <div v-else class="no-comments-tip text-center py-4">
                  <i class="fas fa-comment-slash fa-2x mb-2"></i>
                  <p>暂无评论数据，快来发表第一条评论吧！</p>
                </div>
              </div>
            </el-card>
          </div>
        </el-col>
      </el-row>
      
      <!-- 评论区域 -->
      <div class="comments-section mt-5">
        <h2 class="section-title">
          <i class="fas fa-comments me-2"></i>用户评论
        </h2>
        
        <!-- 评论表单 -->
        <comment-form 
          :movie-id="movieId" 
          @comment-submitted="handleCommentSubmitted"
          @view-comments="scrollToComments"
        />
        
        <!-- 评论列表 -->
        <div ref="commentsListRef" class="comments-list">
          <el-card v-if="comments.length > 0" class="comments-card">
            <template #header>
              <div class="card-header">
                <span>全部评论 ({{ comments.length }})</span>
                <el-select v-model="commentFilter" placeholder="筛选评论" size="small">
                  <el-option label="全部评论" value="all" />
                  <el-option label="只看正面评价" value="positive" />
                  <el-option label="只看中性评价" value="neutral" />
                  <el-option label="只看负面评价" value="negative" />
                </el-select>
              </div>
            </template>
            
            <div class="comment-items">
              <div 
                v-for="comment in filteredComments" 
                :key="comment.id" 
                class="comment-item animate__animated animate__fadeIn"
              >
                <div class="comment-header">
                  <div class="user-info">
                    <i class="fas fa-user-circle"></i>
                    <span class="username">{{ comment.username }}</span>
                  </div>
                  <div class="comment-meta">
                    <el-tag 
                      :type="getSentimentType(comment.sentiment)" 
                      size="small" 
                      effect="dark"
                    >
                      {{ getSentimentLabel(comment.sentiment) }}
                    </el-tag>
                    <span class="comment-time ms-2">{{ formatDateTime(comment.timestamp) }}</span>
                  </div>
                </div>
                <div class="comment-content">
                  {{ comment.content }}
                </div>
              </div>
            </div>
            
            <!-- 加载更多按钮 -->
            <div v-if="hasMoreComments" class="load-more text-center mt-3">
              <el-button type="primary" plain @click="loadMoreComments" :loading="loadingMoreComments">
                加载更多评论
              </el-button>
            </div>
          </el-card>
          
          <!-- 无评论提示 -->
          <el-empty 
            v-else 
            description="暂无评论，快来发表第一条评论吧！" 
            class="mt-4"
          >
            <template #image>
              <i class="fas fa-comments fa-4x text-muted"></i>
            </template>
          </el-empty>
        </div>
      </div>
      
      <!-- 相关推荐 -->
      <div class="related-movies mt-5">
        <h2 class="section-title">
          <i class="fas fa-film me-2"></i>相关推荐
        </h2>
        
        <el-row :gutter="20">
          <el-col 
            v-for="relatedMovie in relatedMovies" 
            :key="relatedMovie.id" 
            :xs="12" 
            :sm="8" 
            :md="6" 
            :lg="4"
            class="mb-4"
          >
            <el-card 
              class="related-movie-card animate__animated animate__fadeIn" 
              shadow="hover"
              @click="navigateToMovie(relatedMovie.id)"
            >
              <div class="related-poster">
                <img :src="relatedMovie.poster_url" :alt="relatedMovie.title" />
              </div>
              <div class="related-title">{{ relatedMovie.title }}</div>
            </el-card>
          </el-col>
        </el-row>
      </div>
    </div>
    
    <!-- 返回顶部按钮 -->
    <el-backtop :right="20" :bottom="20" />
  </div>
</template>

<script>
import { ref, reactive, computed, onMounted, nextTick, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import axios from 'axios';
import * as echarts from 'echarts';
import CommentForm from '@/components/CommentForm.vue';
import commentApi from '@/api/comment';
import analysisApi from '@/api/analysis';

export default {
  name: 'MovieDetail',
  components: {
    CommentForm
  },
  setup() {
    // 路由相关
    const route = useRoute();
    const router = useRouter();
    
    // 电影ID
    const movieId = computed(() => route.params.id);
    
    // 状态变量
    const loading = ref(true);
    const error = ref('');
    const movie = ref(null);
    const comments = ref([]);
    const commentFilter = ref('all');
    const sentimentStats = reactive({
      positive: 0,
      neutral: 0,
      negative: 0,
      total: 0
    });
    const relatedMovies = ref([]);
    const loadingMoreComments = ref(false);
    const hasMoreComments = ref(false);
    const page = ref(1);
    const pageSize = 10;
    
    // DOM引用
    const sentimentChartRef = ref(null);
    const commentsListRef = ref(null);
    let sentimentChart = null;
    
    // 计算属性：过滤后的评论
    const filteredComments = computed(() => {
      if (commentFilter.value === 'all') {
        return comments.value;
      }
      return comments.value.filter(comment => comment.sentiment === commentFilter.value);
    });
    
    // 方法：获取电影详情
    const fetchMovieDetail = async () => {
      loading.value = true;
      error.value = '';
      
      try {
        const response = await axios.get(`/api/movies/${movieId.value}`);
        if (response.data.success) {
          movie.value = response.data.movie;
          
          // 提取评论数据
          if (movie.value.comments) {
            comments.value = movie.value.comments;
            hasMoreComments.value = comments.value.length >= pageSize;
          }
          
          // 提取情感统计数据
          if (movie.value.sentiment_stats) {
            Object.assign(sentimentStats, movie.value.sentiment_stats);
          }
          
          // 获取相关推荐电影
          fetchRelatedMovies();
        } else {
          error.value = response.data.message || '获取电影详情失败';
        }
      } catch (err) {
        error.value = '获取电影详情失败: ' + (err.message || '未知错误');
        console.error('获取电影详情错误:', err);
      } finally {
        loading.value = false;
      }
    };
    
    // 方法：获取相关推荐电影
    const fetchRelatedMovies = async () => {
      try {
        const response = await axios.get('/api/movies');
        if (response.data.success) {
          // 过滤掉当前电影，最多显示6部相关电影
          relatedMovies.value = response.data.movies
            .filter(m => m.id !== parseInt(movieId.value))
            .slice(0, 6);
        }
      } catch (err) {
        console.error('获取相关电影错误:', err);
      }
    };
    
    // 方法：加载更多评论
    const loadMoreComments = async () => {
      if (loadingMoreComments.value) return;
      
      loadingMoreComments.value = true;
      page.value += 1;
      
      try {
        const response = await commentApi.getComments({
          movie_id: movieId.value,
          page: page.value,
          page_size: pageSize
        });
        
        if (response && response.length > 0) {
          comments.value = [...comments.value, ...response];
          hasMoreComments.value = response.length >= pageSize;
        } else {
          hasMoreComments.value = false;
        }
      } catch (err) {
        ElMessage.error('加载更多评论失败');
        console.error('加载更多评论错误:', err);
      } finally {
        loadingMoreComments.value = false;
      }
    };
    
    // 方法：处理新评论提交
    const handleCommentSubmitted = (newComment) => {
      // 将新评论添加到列表顶部
      comments.value = [newComment, ...comments.value];
      
      // 更新情感统计
      sentimentStats[newComment.sentiment] += 1;
      sentimentStats.total += 1;
      
      // 重新渲染图表
      nextTick(() => {
        initSentimentChart();
      });
      
      ElMessage.success('评论提交成功');
    };
    
    // 方法：滚动到评论列表
    const scrollToComments = () => {
      nextTick(() => {
        if (commentsListRef.value) {
          commentsListRef.value.scrollIntoView({ behavior: 'smooth' });
        }
      });
    };
    
    // 方法：导航到其他电影详情页
    const navigateToMovie = (id) => {
      if (id === parseInt(movieId.value)) return;
      
      router.push({ name: 'MovieDetail', params: { id } });
    };
    
    // 方法：初始化情感分析饼图
    const initSentimentChart = () => {
      if (!sentimentChartRef.value) return;
      
      if (sentimentChart) {
        sentimentChart.dispose();
      }
      
      // 检查 DOM 尺寸
      const chartDom = sentimentChartRef.value;
      let rect = chartDom.getBoundingClientRect();
      
      // 如果尺寸为0，强制设置
      if (rect.width === 0 || rect.height === 0) {
        chartDom.style.width = '100%';
        chartDom.style.height = '300px';
        chartDom.style.minHeight = '300px';
        chartDom.style.minWidth = '200px';
      }
      
      sentimentChart = echarts.init(chartDom);
      
      const option = {
        tooltip: {
          trigger: 'item',
          formatter: '{b}: {c} ({d}%)'
        },
        legend: {
          orient: 'horizontal',
          bottom: 0,
          data: ['正面评价', '中性评价', '负面评价']
        },
        series: [
          {
            name: '情感分布',
            type: 'pie',
            radius: ['40%', '70%'],
            avoidLabelOverlap: false,
            itemStyle: {
              borderRadius: 10,
              borderColor: '#fff',
              borderWidth: 2
            },
            label: {
              show: false,
              position: 'center'
            },
            emphasis: {
              label: {
                show: true,
                fontSize: '18',
                fontWeight: 'bold'
              }
            },
            labelLine: {
              show: false
            },
            data: [
              { 
                value: sentimentStats.positive, 
                name: '正面评价',
                itemStyle: { color: '#67C23A' }
              },
              { 
                value: sentimentStats.neutral, 
                name: '中性评价',
                itemStyle: { color: '#E6A23C' }
              },
              { 
                value: sentimentStats.negative, 
                name: '负面评价',
                itemStyle: { color: '#F56C6C' }
              }
            ]
          }
        ]
      };
      
      sentimentChart.setOption(option);
      
      // 响应窗口大小变化
      window.addEventListener('resize', () => {
        sentimentChart && sentimentChart.resize();
      });
    };
    
    // 辅助函数：格式化日期
    const formatDate = (dateString) => {
      if (!dateString) return '未知';
      
      const date = new Date(dateString);
      return date.toLocaleDateString();
    };
    
    // 辅助函数：格式化日期时间
    const formatDateTime = (dateTimeString) => {
      if (!dateTimeString) return '未知';
      
      const date = new Date(dateTimeString);
      return date.toLocaleString();
    };
    
    // 辅助函数：获取情感类型对应的样式
    const getSentimentType = (sentiment) => {
      switch (sentiment) {
        case 'positive': return 'success';
        case 'neutral': return 'warning';
        case 'negative': return 'danger';
        default: return 'info';
      }
    };
    
    // 辅助函数：获取情感标签文本
    const getSentimentLabel = (sentiment) => {
      switch (sentiment) {
        case 'positive': return '正面评价';
        case 'neutral': return '中性评价';
        case 'negative': return '负面评价';
        default: return '未知';
      }
    };
    
    // 监听路由参数变化，重新加载电影详情
    watch(() => route.params.id, (newId, oldId) => {
      if (newId !== oldId) {
        page.value = 1;
        fetchMovieDetail();
      }
    });
    
    // 组件挂载时
    onMounted(() => {
      fetchMovieDetail();
      
      // 初始化图表（在数据加载完成后）
      watch(() => loading.value, (newVal) => {
        if (!newVal && sentimentStats.total > 0) {
          nextTick(() => {
            initSentimentChart();
          });
        }
      });
    });
    
    return {
      movieId,
      loading,
      error,
      movie,
      comments,
      commentFilter,
      filteredComments,
      sentimentStats,
      relatedMovies,
      loadingMoreComments,
      hasMoreComments,
      sentimentChartRef,
      commentsListRef,
      fetchMovieDetail,
      loadMoreComments,
      handleCommentSubmitted,
      scrollToComments,
      navigateToMovie,
      formatDate,
      formatDateTime,
      getSentimentType,
      getSentimentLabel
    };
  }
};
</script>

<style scoped>
.movie-detail-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.loading-container {
  padding: 20px;
}

.movie-header {
  margin-bottom: 30px;
}

.poster-container {
  display: flex;
  justify-content: center;
}

.poster-wrapper {
  position: relative;
  overflow: hidden;
  border-radius: 10px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
  transition: all 0.3s ease;
}

.poster-wrapper:hover {
  transform: translateY(-5px);
  box-shadow: 0 15px 40px rgba(0, 0, 0, 0.3);
}

.movie-poster {
  width: 100%;
  height: auto;
  display: block;
}

.movie-title {
  font-size: 2rem;
  font-weight: bold;
  margin-bottom: 10px;
  color: #303133;
}

.movie-meta {
  color: #606266;
  font-size: 0.9rem;
}

.release-date {
  margin-right: 15px;
}

.movie-description {
  margin-top: 15px;
  line-height: 1.6;
  color: #606266;
}

.sentiment-stats-card {
  margin-top: 20px;
  border-radius: 10px;
  overflow: hidden;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
}

.sentiment-stats {
  padding: 10px 0;
}

.stat-item {
  text-align: center;
  padding: 15px;
  border-radius: 10px;
  transition: all 0.3s ease;
}

.stat-item:hover {
  transform: translateY(-5px);
}

.stat-item.positive {
  background-color: rgba(103, 194, 58, 0.1);
}

.stat-item.neutral {
  background-color: rgba(230, 162, 60, 0.1);
}

.stat-item.negative {
  background-color: rgba(245, 108, 108, 0.1);
}

.stat-icon {
  font-size: 2rem;
  margin-bottom: 10px;
}

.stat-item.positive .stat-icon {
  color: #67C23A;
}

.stat-item.neutral .stat-icon {
  color: #E6A23C;
}

.stat-item.negative .stat-icon {
  color: #F56C6C;
}

.stat-value {
  font-size: 1.8rem;
  font-weight: bold;
  margin-bottom: 5px;
}

.stat-label {
  color: #606266;
  font-size: 0.9rem;
}

.sentiment-chart-container {
  height: 300px;
  width: 100%;
}

.sentiment-chart {
  height: 100%;
  width: 100%;
}

.section-title {
  font-size: 1.5rem;
  font-weight: bold;
  margin-bottom: 20px;
  padding-bottom: 10px;
  border-bottom: 2px solid #f0f2f5;
  color: #303133;
}

.comments-card {
  border-radius: 10px;
  overflow: hidden;
}

.comment-items {
  max-height: 600px;
  overflow-y: auto;
}

.comment-item {
  padding: 15px;
  border-bottom: 1px solid #f0f2f5;
}

.comment-item:last-child {
  border-bottom: none;
}

.comment-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.user-info {
  display: flex;
  align-items: center;
}

.user-info i {
  font-size: 1.2rem;
  margin-right: 8px;
  color: #409EFF;
}

.username {
  font-weight: bold;
  color: #303133;
}

.comment-meta {
  display: flex;
  align-items: center;
}

.comment-time {
  color: #909399;
  font-size: 0.8rem;
}

.comment-content {
  line-height: 1.6;
  color: #606266;
  white-space: pre-line;
}

.load-more {
  margin-top: 15px;
}

.related-movies {
  margin-top: 40px;
}

.related-movie-card {
  cursor: pointer;
  transition: all 0.3s ease;
  height: 100%;
  border-radius: 10px;
  overflow: hidden;
}

.related-movie-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
}

.related-poster {
  height: 200px;
  overflow: hidden;
}

.related-poster img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s ease;
}

.related-movie-card:hover .related-poster img {
  transform: scale(1.05);
}

.related-title {
  padding: 10px;
  text-align: center;
  font-weight: bold;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.no-comments-tip {
  color: #909399;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .movie-title {
    font-size: 1.5rem;
    margin-top: 15px;
  }
  
  .stat-item {
    margin-bottom: 15px;
  }
  
  .sentiment-chart-container {
    height: 250px;
  }
}
</style>