<template>
  <div class="movie-card-wrapper">
    <el-card 
      class="movie-card animate__animated animate__fadeIn" 
      shadow="hover"
      @click="navigateToDetail"
    >
      <!-- 电影海报 -->
      <div class="poster-container">
        <img :src="movie.poster_url" :alt="movie.title" class="movie-poster">
        <div class="movie-overlay">
          <el-button type="primary" size="small" class="detail-btn" @click.stop="navigateToDetail">
            <i class="fas fa-info-circle me-1"></i>查看详情
          </el-button>
        </div>
        
        <!-- 情感分析标签 -->
        <div class="sentiment-badge" v-if="hasSentimentData">
          <el-tooltip 
            :content="`正面: ${movie.sentiment_stats?.positive || 0}, 中性: ${movie.sentiment_stats?.neutral || 0}, 负面: ${movie.sentiment_stats?.negative || 0}`" 
            placement="top"
          >
            <div class="sentiment-indicator">
              <div class="sentiment-bar">
                <div 
                  class="sentiment-positive" 
                  :style="{ width: positivePercentage + '%' }"
                ></div>
                <div 
                  class="sentiment-neutral" 
                  :style="{ width: neutralPercentage + '%' }"
                ></div>
                <div 
                  class="sentiment-negative" 
                  :style="{ width: negativePercentage + '%' }"
                ></div>
              </div>
            </div>
          </el-tooltip>
        </div>
      </div>
      
      <!-- 电影信息 -->
      <div class="movie-info">
        <h3 class="movie-title">{{ movie.title }}</h3>
        <p class="movie-date" v-if="movie.release_date">
          <i class="fas fa-calendar-alt me-1"></i>{{ formatDate(movie.release_date) }}
        </p>
        <p class="movie-description">{{ truncateDescription(movie.description) }}</p>
        
        <!-- 评论统计 -->
        <div class="comment-stats" v-if="hasSentimentData">
          <div class="stats-item">
            <i class="fas fa-comments"></i>
            <span>{{ totalComments }} 评论</span>
          </div>
          <div class="sentiment-stats">
            <el-tooltip content="正面评论" placement="top">
              <div class="stats-item positive">
                <i class="fas fa-smile"></i>
                <span>{{ movie.sentiment_stats?.positive || 0 }}</span>
              </div>
            </el-tooltip>
            <el-tooltip content="中性评论" placement="top">
              <div class="stats-item neutral">
                <i class="fas fa-meh"></i>
                <span>{{ movie.sentiment_stats?.neutral || 0 }}</span>
              </div>
            </el-tooltip>
            <el-tooltip content="负面评论" placement="top">
              <div class="stats-item negative">
                <i class="fas fa-frown"></i>
                <span>{{ movie.sentiment_stats?.negative || 0 }}</span>
              </div>
            </el-tooltip>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script>
import { computed } from 'vue';
import { useRouter } from 'vue-router';

export default {
  name: 'MovieCard',
  props: {
    movie: {
      type: Object,
      required: true
    },
    showSentiment: {
      type: Boolean,
      default: true
    }
  },
  setup(props) {
    const router = useRouter();
    
    // 计算属性：检查是否有情感数据
    const hasSentimentData = computed(() => {
      return props.showSentiment && 
        props.movie.sentiment_stats && 
        props.movie.sentiment_stats.total > 0;
    });
    
    // 计算属性：总评论数
    const totalComments = computed(() => {
      if (!props.movie.sentiment_stats) return 0;
      return props.movie.sentiment_stats.total || 0;
    });
    
    // 计算属性：正面评论百分比
    const positivePercentage = computed(() => {
      if (!hasSentimentData.value) return 0;
      return (props.movie.sentiment_stats.positive / totalComments.value) * 100;
    });
    
    // 计算属性：中性评论百分比
    const neutralPercentage = computed(() => {
      if (!hasSentimentData.value) return 0;
      return (props.movie.sentiment_stats.neutral / totalComments.value) * 100;
    });
    
    // 计算属性：负面评论百分比
    const negativePercentage = computed(() => {
      if (!hasSentimentData.value) return 0;
      return (props.movie.sentiment_stats.negative / totalComments.value) * 100;
    });
    
    // 方法：截断描述文本
    const truncateDescription = (text) => {
      if (!text) return '';
      return text.length > 100 ? text.substring(0, 100) + '...' : text;
    };
    
    // 方法：格式化日期
    const formatDate = (dateString) => {
      if (!dateString) return '';
      const date = new Date(dateString);
      return date.toLocaleDateString('zh-CN', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
      });
    };
    
    // 方法：导航到电影详情页
    const navigateToDetail = () => {
      router.push(`/movie/${props.movie.id}`);
    };
    
    return {
      hasSentimentData,
      totalComments,
      positivePercentage,
      neutralPercentage,
      negativePercentage,
      truncateDescription,
      formatDate,
      navigateToDetail
    };
  }
};
</script>

<style scoped>
.movie-card-wrapper {
  margin-bottom: 20px;
  height: 100%;
}

.movie-card {
  height: 100%;
  border-radius: 10px;
  overflow: hidden;
  transition: all 0.3s ease;
  cursor: pointer;
  display: flex;
  flex-direction: column;
}

.movie-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 20px rgba(0, 0, 0, 0.15);
}

.poster-container {
  position: relative;
  overflow: hidden;
  border-radius: 8px;
  height: 300px;
}

.movie-poster {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.5s ease;
}

.movie-card:hover .movie-poster {
  transform: scale(1.05);
}

.movie-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  opacity: 0;
  transition: opacity 0.3s ease;
}

.movie-card:hover .movie-overlay {
  opacity: 1;
}

.detail-btn {
  transform: translateY(20px);
  transition: transform 0.3s ease;
}

.movie-card:hover .detail-btn {
  transform: translateY(0);
}

.sentiment-badge {
  position: absolute;
  bottom: 0;
  left: 0;
  width: 100%;
  padding: 8px;
  background: rgba(0, 0, 0, 0.7);
}

.sentiment-indicator {
  width: 100%;
}

.sentiment-bar {
  display: flex;
  height: 6px;
  width: 100%;
  border-radius: 3px;
  overflow: hidden;
}

.sentiment-positive {
  background-color: #67C23A;
  height: 100%;
}

.sentiment-neutral {
  background-color: #E6A23C;
  height: 100%;
}

.sentiment-negative {
  background-color: #F56C6C;
  height: 100%;
}

.movie-info {
  padding: 15px 0;
  flex-grow: 1;
  display: flex;
  flex-direction: column;
}

.movie-title {
  margin: 0 0 10px 0;
  font-size: 18px;
  font-weight: bold;
  color: #303133;
}

.movie-date {
  font-size: 14px;
  color: #909399;
  margin-bottom: 10px;
}

.movie-description {
  font-size: 14px;
  color: #606266;
  line-height: 1.5;
  margin-bottom: 15px;
  flex-grow: 1;
}

.comment-stats {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: auto;
  padding-top: 10px;
  border-top: 1px solid #EBEEF5;
}

.sentiment-stats {
  display: flex;
  gap: 15px;
}

.stats-item {
  display: flex;
  align-items: center;
  font-size: 14px;
  color: #606266;
}

.stats-item i {
  margin-right: 5px;
}

.stats-item.positive i {
  color: #67C23A;
}

.stats-item.neutral i {
  color: #E6A23C;
}

.stats-item.negative i {
  color: #F56C6C;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .poster-container {
    height: 200px;
  }
  
  .movie-title {
    font-size: 16px;
  }
  
  .movie-description {
    font-size: 13px;
  }
}
</style>