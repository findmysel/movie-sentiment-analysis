<template>
  <div 
    class="recommend-card animate__animated animate__fadeIn"
    :class="{ 'highlight': highlight }"
    @click="$emit('click')"
  >
    <!-- 电影海报 -->
    <div class="poster-container">
      <img 
        v-if="movie.poster_url" 
        :src="movie.poster_url" 
        :alt="movie.title" 
        class="movie-poster"
        @error="handleImageError"
      />
      <div v-else class="poster-placeholder">
        <i class="fas fa-film"></i>
      </div>
      
      <!-- 推荐标签 -->
      <div class="recommend-badge" v-if="showBadge">
        <i class="fas fa-thumbs-up me-1"></i>推荐
      </div>
      
      <!-- 相似度标签 -->
      <div class="similarity-badge" v-if="similarity !== null">
        <i class="fas fa-percentage me-1"></i>{{ Math.round(similarity * 100) }}%相似
      </div>
    </div>
    
    <!-- 电影信息 -->
    <div class="movie-info">
      <h3 class="movie-title" :title="movie.title">{{ movie.title }}</h3>
      
      <!-- 情感分析标签 -->
      <div class="sentiment-tags" v-if="showSentiment && movie.sentiment_stats">
        <el-tag size="small" type="success" v-if="movie.sentiment_stats.positive > 0">
          正面 {{ movie.sentiment_stats.positive }}
        </el-tag>
        <el-tag size="small" type="warning" v-if="movie.sentiment_stats.neutral > 0">
          中性 {{ movie.sentiment_stats.neutral }}
        </el-tag>
        <el-tag size="small" type="danger" v-if="movie.sentiment_stats.negative > 0">
          负面 {{ movie.sentiment_stats.negative }}
        </el-tag>
      </div>
      
      <!-- 电影描述 -->
      <p class="movie-description" v-if="movie.description">
        {{ truncateDescription(movie.description) }}
      </p>
      <p class="movie-description placeholder" v-else>暂无电影描述</p>
      
      <!-- 操作按钮 -->
      <div class="card-actions">
        <el-button 
          type="primary" 
          size="small" 
          @click.stop="$emit('view-details')"
        >
          查看详情
        </el-button>
        <el-button 
          type="success" 
          size="small" 
          @click.stop="$emit('add-to-favorites')"
          v-if="showFavoriteButton"
        >
          <i class="fas fa-heart me-1"></i>收藏
        </el-button>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed } from 'vue';

export default {
  name: 'RecommendCard',
  props: {
    movie: {
      type: Object,
      required: true
    },
    highlight: {
      type: Boolean,
      default: false
    },
    similarity: {
      type: Number,
      default: null
    },
    showBadge: {
      type: Boolean,
      default: true
    },
    showSentiment: {
      type: Boolean,
      default: true
    },
    showFavoriteButton: {
      type: Boolean,
      default: false
    }
  },
  emits: ['click', 'view-details', 'add-to-favorites'],
  setup(props) {
    // 默认图片URL
    const defaultPosterUrl = 'https://picsum.photos/300/450?random=' + Math.floor(Math.random() * 100);
    
    // 处理图片加载错误
    const handleImageError = (e) => {
      e.target.src = defaultPosterUrl;
    };
    
    // 截断描述文本
    const truncateDescription = (text) => {
      if (!text) return '';
      return text.length > 100 ? text.substring(0, 100) + '...' : text;
    };
    
    return {
      handleImageError,
      truncateDescription
    };
  }
};
</script>

<style scoped>
.recommend-card {
  display: flex;
  flex-direction: column;
  height: 100%;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
  background-color: #fff;
  cursor: pointer;
  position: relative;
}

.recommend-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 16px 0 rgba(0, 0, 0, 0.2);
}

.highlight {
  border: 2px solid #ffc107;
  box-shadow: 0 4px 12px rgba(255, 193, 7, 0.3);
}

.poster-container {
  position: relative;
  height: 200px;
  overflow: hidden;
}

.movie-poster {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.5s ease;
}

.recommend-card:hover .movie-poster {
  transform: scale(1.05);
}

.poster-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #f0f0f0;
  color: #909399;
  font-size: 3rem;
}

.recommend-badge {
  position: absolute;
  top: 10px;
  right: 10px;
  background-color: #ffc107;
  color: #fff;
  padding: 3px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: bold;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.similarity-badge {
  position: absolute;
  bottom: 10px;
  left: 10px;
  background-color: rgba(0, 0, 0, 0.7);
  color: #fff;
  padding: 3px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: bold;
}

.movie-info {
  padding: 15px;
  display: flex;
  flex-direction: column;
  flex: 1;
}

.movie-title {
  margin: 0 0 10px;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sentiment-tags {
  display: flex;
  gap: 5px;
  margin-bottom: 10px;
  flex-wrap: wrap;
}

.movie-description {
  font-size: 14px;
  color: #606266;
  margin-bottom: 15px;
  flex: 1;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.movie-description.placeholder {
  color: #909399;
  font-style: italic;
}

.card-actions {
  display: flex;
  justify-content: space-between;
  margin-top: auto;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .poster-container {
    height: 180px;
  }
  
  .movie-title {
    font-size: 14px;
  }
  
  .movie-description {
    font-size: 12px;
    -webkit-line-clamp: 2;
  }
}
</style>