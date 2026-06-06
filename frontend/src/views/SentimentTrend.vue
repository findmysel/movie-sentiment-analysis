<template>
  <div class="sentiment-trend-page">
    <div class="page-header animate__animated animate__fadeIn">
      <h2 class="page-title">
        <i class="fas fa-chart-line me-2"></i>电影评论情感趋势分析
      </h2>
      <p class="page-description text-muted">
        通过深度学习模型分析电影评论情感，直观展示情感分布和变化趋势
      </p>
    </div>

    <el-card class="intro-card animate__animated animate__fadeInUp mb-4" shadow="hover">
      <div class="intro-content">
        <div class="intro-icon">
          <i class="fas fa-info-circle"></i>
        </div>
        <div class="intro-text">
          <h4>什么是情感分析?</h4>
          <p>
            情感分析是利用自然语言处理技术，分析文本中表达的情感倾向。
            本系统基于BERT深度学习模型，将评论分为正面、中性和负面三类，
            帮助您了解观众对电影的真实评价和情感变化趋势。
          </p>
        </div>
      </div>
    </el-card>

    <!-- 网络连接检查提示 -->
    <el-alert
      v-if="!isOnline"
      title="网络连接已断开"
      type="error"
      description="请检查您的网络连接，确保可以正常访问互联网。"
      show-icon
      :closable="false"
      class="mb-4 animate__animated animate__fadeIn"
    />

    <!-- 情感分析图表组件 -->
    <SentimentChart 
      title="电影评论情感趋势" 
      :showMovieFilter="true"
      :showPeriodFilter="true"
      :showRefreshButton="true"
      chartLayout="horizontal"
      ref="sentimentChartRef"
    />

    <!-- 实时情感分析工具 -->
    <el-card class="realtime-analysis-card animate__animated animate__fadeInUp mt-4" shadow="hover">
      <template #header>
        <div class="card-header">
          <h3><i class="fas fa-bolt me-2"></i>实时情感分析工具</h3>
          <p class="text-muted mb-0">输入任意文本，立即获取情感分析结果</p>
        </div>
      </template>
      <div class="realtime-analysis-content">
        <el-input
          v-model="analysisText"
          type="textarea"
          :rows="4"
          placeholder="请输入您想要分析的文本内容..."
          @input="debounceAnalyze"
          :disabled="!isOnline"
        ></el-input>
        
        <div class="analysis-result mt-3" v-if="analysisText.trim()">
          <div class="result-loading" v-if="analyzing">
            <el-skeleton :rows="3" animated />
          </div>
          <div v-else class="result-content">
            <div class="sentiment-badge-container">
              <div class="sentiment-label">情感倾向:</div>
              <el-tag :type="getSentimentType(analysisResult.sentiment)" size="large" effect="light">
                {{ getSentimentLabel(analysisResult.sentiment) }}
              </el-tag>
            </div>
            
            <div class="confidence-container mt-3">
              <div class="confidence-label">置信度:</div>
              <el-progress 
                :percentage="Math.round(analysisResult.confidence * 100)" 
                :color="getSentimentColor(analysisResult.sentiment)"
                :stroke-width="20"
                :show-text="true"
              ></el-progress>
            </div>
          </div>
        </div>
        
        <div class="analysis-tips mt-3" v-if="!analysisText.trim() && isOnline">
          <i class="fas fa-lightbulb text-warning me-2"></i>
          <span>提示: 输入电影评论文本，系统将自动分析其情感倾向</span>
        </div>
        
        <div class="analysis-tips mt-3" v-if="!isOnline">
          <i class="fas fa-exclamation-triangle text-danger me-2"></i>
          <span>网络连接已断开，实时分析功能暂不可用</span>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted } from 'vue';
import SentimentChart from '@/components/SentimentChart.vue';
import { ElMessage } from 'element-plus';

export default {
  name: 'SentimentTrend',
  components: {
    SentimentChart
  },
  setup() {
    const analysisText = ref('');
    const analysisResult = ref({
      sentiment: 'neutral',
      confidence: 0
    });
    const analyzing = ref(false);
    const isOnline = ref(navigator.onLine);
    const sentimentChartRef = ref(null);
    let debounceTimer = null;
    let networkCheckInterval = null;

    // 检查网络连接状态
    const checkNetworkConnection = () => {
      const currentStatus = navigator.onLine;
      if (currentStatus !== isOnline.value) {
        isOnline.value = currentStatus;
        if (currentStatus) {
          ElMessage.success('网络连接已恢复');
          // 网络恢复后尝试重新加载图表
          if (sentimentChartRef.value && typeof sentimentChartRef.value.retryLoadChart === 'function') {
            setTimeout(() => {
              sentimentChartRef.value.retryLoadChart();
            }, 1000);
          }
        } else {
          ElMessage.error('网络连接已断开，部分功能可能不可用');
        }
      }
    };

    // 实时分析文本情感
    const analyzeText = async () => {
      if (!analysisText.value.trim() || !isOnline.value) {
        analysisResult.value = {
          sentiment: 'neutral',
          confidence: 0
        };
        return;
      }

      analyzing.value = true;
      try {
        const response = await fetch('/api/analyze', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            text: analysisText.value
          }),
          // 添加超时处理
          signal: AbortSignal.timeout(10000)
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();
        if (data.success) {
          analysisResult.value = {
            sentiment: data.sentiment,
            confidence: data.confidence || 0.8
          };
        } else {
          throw new Error(data.message || '分析失败');
        }
      } catch (error) {
        console.error('情感分析失败:', error);
        
        // 检查是否是网络错误
        if (!navigator.onLine || error.name === 'AbortError') {
          ElMessage.error('网络连接异常，请检查您的网络设置');
          isOnline.value = false;
        } else {
          ElMessage.error('情感分析请求失败，请稍后再试');
        }
        
        analysisResult.value = {
          sentiment: 'neutral',
          confidence: 0
        };
      } finally {
        analyzing.value = false;
      }
    };

    // 防抖处理，避免频繁请求
    const debounceAnalyze = () => {
      if (!isOnline.value) {
        ElMessage.warning('网络连接已断开，无法进行实时分析');
        return;
      }
      
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => {
        analyzeText();
      }, 500);
    };

    // 获取情感标签文本
    const getSentimentLabel = (sentiment) => {
      const labels = {
        'positive': '正面情感',
        'neutral': '中性情感',
        'negative': '负面情感'
      };
      return labels[sentiment] || '未知';
    };

    // 获取情感对应的Element UI标签类型
    const getSentimentType = (sentiment) => {
      const types = {
        'positive': 'success',
        'neutral': 'warning',
        'negative': 'danger'
      };
      return types[sentiment] || 'info';
    };

    // 获取情感对应的颜色
    const getSentimentColor = (sentiment) => {
      const colors = {
        'positive': '#67C23A',
        'neutral': '#E6A23C',
        'negative': '#F56C6C'
      };
      return colors[sentiment] || '#909399';
    };

    // 网络状态变化处理
    const handleNetworkChange = () => {
      checkNetworkConnection();
    };

    onMounted(() => {
      // 添加网络状态监听
      window.addEventListener('online', handleNetworkChange);
      window.addEventListener('offline', handleNetworkChange);
      
      // 定期检查网络状态
      networkCheckInterval = setInterval(checkNetworkConnection, 10000);
      
      // 初始检查网络状态
      checkNetworkConnection();
    });

    onUnmounted(() => {
      // 移除网络状态监听
      window.removeEventListener('online', handleNetworkChange);
      window.removeEventListener('offline', handleNetworkChange);
      
      // 清除定时器
      clearInterval(networkCheckInterval);
      clearTimeout(debounceTimer);
    });

    return {
      analysisText,
      analysisResult,
      analyzing,
      isOnline,
      sentimentChartRef,
      debounceAnalyze,
      getSentimentLabel,
      getSentimentType,
      getSentimentColor
    };
  }
};
</script>

<style scoped>
.sentiment-trend-page {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 30px;
  text-align: center;
}

.page-title {
  font-size: 28px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 10px;
}

.page-description {
  font-size: 16px;
  max-width: 700px;
  margin: 0 auto;
}

.intro-card {
  margin-bottom: 30px;
  border-radius: 10px;
  overflow: hidden;
}

.intro-content {
  display: flex;
  align-items: center;
}

.intro-icon {
  font-size: 36px;
  color: #409EFF;
  margin-right: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.intro-text h4 {
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 10px;
  color: #303133;
}

.intro-text p {
  color: #606266;
  line-height: 1.6;
  margin: 0;
}

.card-header {
  margin-bottom: 0;
}

.card-header h3 {
  font-size: 20px;
  font-weight: 600;
  margin-bottom: 5px;
  color: #303133;
}

.realtime-analysis-content {
  padding: 10px 0;
}

.sentiment-badge-container {
  display: flex;
  align-items: center;
  margin-bottom: 10px;
}

.sentiment-label, .confidence-label {
  font-weight: 500;
  margin-right: 10px;
  min-width: 80px;
}

.analysis-tips {
  color: #909399;
  font-size: 14px;
  display: flex;
  align-items: center;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .intro-content {
    flex-direction: column;
    text-align: center;
  }
  
  .intro-icon {
    margin-right: 0;
    margin-bottom: 15px;
  }
}
</style>