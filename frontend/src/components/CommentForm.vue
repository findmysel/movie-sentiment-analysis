<template>
  <div class="comment-form-container">
    <el-card class="box-card animate__animated animate__fadeIn">
      <template #header>
        <div class="card-header">
          <span><i class="fas fa-comment-dots me-2"></i>发表您的评论</span>
        </div>
      </template>
      
      <!-- 评论表单 -->
      <el-form :model="commentForm" :rules="rules" ref="commentFormRef" @submit.prevent="submitComment">
        <el-form-item prop="content">
          <el-input
            v-model="commentForm.content"
            type="textarea"
            :rows="4"
            placeholder="请分享您对这部电影的看法..."
            @input="handleInputChange"
            :maxlength="500"
            show-word-limit
            :disabled="submitting"
          />
        </el-form-item>
        
        <!-- 实时情感分析结果 -->
        <div v-if="commentForm.content && realtimeAnalysis.sentiment" class="sentiment-preview mb-3 animate__animated animate__fadeIn">
          <div class="d-flex align-items-center">
            <div class="me-3">实时情感分析:</div>
            <el-tag :type="getSentimentType(realtimeAnalysis.sentiment)" effect="dark">
              {{ getSentimentLabel(realtimeAnalysis.sentiment) }}
            </el-tag>
            <div class="ms-3 confidence-text">
              置信度: {{ Math.round(realtimeAnalysis.confidence * 100) }}%
            </div>
          </div>
          <el-progress 
            :percentage="Math.round(realtimeAnalysis.confidence * 100)" 
            :color="getSentimentColor(realtimeAnalysis.sentiment)"
            :stroke-width="10"
            class="mt-2"
          />
        </div>
        
        <!-- 分析中状态 -->
        <div v-if="analyzing && commentForm.content.length >= 5" class="analyzing-status mb-3 animate__animated animate__fadeIn">
          <div class="d-flex align-items-center">
            <el-icon class="is-loading me-2"><Loading /></el-icon>
            <span>正在分析情感...</span>
          </div>
        </div>
        
        <div class="form-actions">
          <el-form-item>
            <div class="d-flex justify-content-between align-items-center">
              <div class="character-count" :class="{ 'text-danger': commentForm.content.length > 500 }">
                {{ commentForm.content.length }}/500
              </div>
              <div>
                <el-button @click="resetForm" plain :disabled="submitting">
                  <i class="fas fa-undo me-1"></i>重置
                </el-button>
                <el-button 
                  type="primary" 
                  @click="submitComment" 
                  :loading="submitting"
                  :disabled="!canSubmit"
                >
                  <i class="fas fa-paper-plane me-1"></i>提交评论
                </el-button>
              </div>
            </div>
          </el-form-item>
        </div>
      </el-form>
      
      <!-- 未登录提示 -->
      <div v-if="!isLoggedIn" class="login-tip mt-2 text-center animate__animated animate__fadeIn">
        <el-alert
          title="请先登录后再发表评论"
          type="warning"
          :closable="false"
          show-icon
        >
          <template #default>
            <div class="mt-2">
              <router-link to="/login" class="login-link">
                <el-button type="primary" size="small">
                  <i class="fas fa-sign-in-alt me-1"></i>去登录
                </el-button>
              </router-link>
              <div class="default-account-tip mt-2">
                <small class="text-muted">默认管理员账户: admin / 123456</small>
              </div>
            </div>
          </template>
        </el-alert>
      </div>
    </el-card>
    
    <!-- 提交成功提示 -->
    <el-dialog
      v-model="submitSuccessDialog"
      title="评论提交成功"
      width="30%"
      center
      :close-on-click-modal="false"
    >
      <div class="text-center">
        <div class="success-icon mb-3">
          <i class="fas fa-check-circle"></i>
        </div>
        <p>您的评论已成功提交并进行了情感分析</p>
        <div class="mt-3">
          <el-tag :type="getSentimentType(submittedSentiment)" effect="dark" size="large">
            {{ getSentimentLabel(submittedSentiment) }}
          </el-tag>
        </div>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="submitSuccessDialog = false">关闭</el-button>
          <el-button type="primary" @click="handleViewComments">
            查看所有评论
          </el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, reactive, computed, onMounted, watch, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import { Loading } from '@element-plus/icons-vue';
import axios from 'axios';

export default {
  name: 'CommentForm',
  components: {
    Loading
  },
  props: {
    movieId: {
      type: [Number, String],
      required: true,
      validator: (value) => {
        return value && !isNaN(Number(value));
      }
    }
  },
  emits: ['comment-submitted', 'view-comments'],
  setup(props, { emit }) {
    // 路由
    const router = useRouter();
    
    // 表单引用
    const commentFormRef = ref(null);
    
    // 表单数据
    const commentForm = reactive({
      content: '',
      movie_id: props.movieId
    });
    
    // 增强的表单验证规则
    const rules = {
      content: [
        { required: true, message: '请输入评论内容', trigger: 'blur' },
        { min: 5, message: '评论内容不能少于5个字符', trigger: 'blur' },
        { max: 500, message: '评论内容不能超过500个字符', trigger: 'blur' },
        {
          validator: (rule, value, callback) => {
            // 检查是否包含恶意内容
            const maliciousPatterns = [
              /<script/i,
              /javascript:/i,
              /on\w+\s*=/i,
              /eval\s*\(/i,
              /document\./i,
              /window\./i,
              /alert\s*\(/i,
              /confirm\s*\(/i,
              /prompt\s*\(/i
            ];
            
            if (maliciousPatterns.some(pattern => pattern.test(value))) {
              callback(new Error('评论内容包含不允许的字符'));
            } else {
              callback();
            }
          },
          trigger: 'blur'
        },
        {
          validator: (rule, value, callback) => {
            // 检查是否为纯空格或特殊字符
            if (value && value.trim().length === 0) {
              callback(new Error('评论内容不能为空'));
            } else if (value && !/[\u4e00-\u9fa5a-zA-Z0-9]/.test(value)) {
              callback(new Error('评论内容必须包含有效字符'));
            } else {
              callback();
            }
          },
          trigger: 'blur'
        }
      ]
    };
    
    // 状态变量
    const submitting = ref(false);
    const analyzing = ref(false);
    const submitSuccessDialog = ref(false);
    const submittedSentiment = ref('neutral');
    const realtimeAnalysis = reactive({
      sentiment: '',
      confidence: 0
    });
    let analysisTimeout = null;
    let analysisController = null;
    
    // 计算属性：检查用户是否已登录
    const isLoggedIn = computed(() => {
      const token = localStorage.getItem('token');
      return !!token;
    });
    
    // 计算属性：是否可以提交
    const canSubmit = computed(() => {
      return isLoggedIn.value && 
             commentForm.content.trim().length >= 5 && 
             commentForm.content.length <= 500 && 
             !submitting.value &&
             !/^\s*$/.test(commentForm.content); // 确保不是纯空格
    });
    
    // 方法：实时情感分析（使用防抖优化）
    const performRealtimeAnalysis = async (text) => {
      if (!text || text.trim().length < 5) {
        realtimeAnalysis.sentiment = '';
        realtimeAnalysis.confidence = 0;
        analyzing.value = false;
        return;
      }
      
      // 取消之前的请求
      if (analysisController) {
        analysisController.abort();
      }
      
      analyzing.value = true;
      analysisController = new AbortController();
      
      try {
        const response = await axios.post('/api/analyze', {
          text: text.trim(),
          method: 'auto'
        }, {
          signal: analysisController.signal,
          timeout: 10000 // 10秒超时
        });
        
        if (response.data.success) {
          realtimeAnalysis.sentiment = response.data.sentiment;
          realtimeAnalysis.confidence = response.data.confidence || 0.8;
        } else {
          console.warn('实时情感分析失败:', response.data.message);
          // 使用降级处理
          const sentiment = simpleRuleBasedAnalysis(text);
          realtimeAnalysis.sentiment = sentiment;
          realtimeAnalysis.confidence = 0.6;
        }
      } catch (error) {
        if (error.name !== 'AbortError' && error.name !== 'CanceledError') {
          console.error('实时情感分析错误:', error);
          // 降级处理：使用简单规则分析
          const sentiment = simpleRuleBasedAnalysis(text);
          realtimeAnalysis.sentiment = sentiment;
          realtimeAnalysis.confidence = 0.6;
        }
      } finally {
        analyzing.value = false;
        analysisController = null;
      }
    };
    
    // 简单规则分析（降级处理）
    const simpleRuleBasedAnalysis = (text) => {
      const positiveWords = ['好', '棒', '喜欢', '爱', '精彩', '优秀', '推荐', '赞', '感人', '震撼', '经典', '值得', '满意', '享受', '美', '帅', '酷', '赞叹', '完美', '出色', '杰出', '卓越', '惊艳', '动人', '温暖', '治愈', '励志'];
      const negativeWords = ['差', '烂', '糟', '讨厌', '失望', '浪费', '无聊', '枯燥', '乏味', '难看', '垃圾', '弱', '无趣', '尴尬', '令人失望', '不值', '后悔', '恶心', '愚蠢', '糟糕', '可怕', '恐怖', '悲伤', '痛苦', '愤怒', '厌恶', '恶劣'];
      
      const positiveCount = positiveWords.filter(word => text.includes(word)).length;
      const negativeCount = negativeWords.filter(word => text.includes(word)).length;
      
      if (positiveCount > negativeCount) return 'positive';
      if (negativeCount > positiveCount) return 'negative';
      return 'neutral';
    };
    
    // 输入变化处理（增强防抖）
    const handleInputChange = (value) => {
      // 清除之前的定时器
      if (analysisTimeout) {
        clearTimeout(analysisTimeout);
      }
      
      // 输入验证：过滤特殊字符
      const filteredValue = value.replace(/[<>]/g, '');
      if (filteredValue !== value) {
        commentForm.content = filteredValue;
        ElMessage.warning('已过滤不允许的字符');
        return;
      }
      
      // 设置新的定时器（防抖）
      analysisTimeout = setTimeout(() => {
        performRealtimeAnalysis(value);
      }, 800);
    };
    
    // 提交评论（增强验证）
    const submitComment = async () => {
      if (!isLoggedIn.value) {
        ElMessage.warning('请先登录后再发表评论');
        router.push('/login');
        return;
      }
      
      if (!canSubmit.value) {
        ElMessage.warning('请检查评论内容是否符合要求');
        return;
      }
      
      // 表单验证
      try {
        const valid = await commentFormRef.value.validate();
        if (!valid) {
          return false;
        }
      } catch (error) {
        console.error('表单验证失败:', error);
        ElMessage.error('表单验证失败，请检查输入内容');
        return;
      }
      
      // 额外的内容验证
      const trimmedContent = commentForm.content.trim();
      if (trimmedContent.length < 5) {
        ElMessage.error('评论内容至少需要5个字符');
        return;
      }
      
      if (trimmedContent.length > 500) {
        ElMessage.error('评论内容不能超过500个字符');
        return;
      }
      
      submitting.value = true;
      
      try {
        const token = localStorage.getItem('token');
        const response = await axios.post('/api/comments', {
          movie_id: parseInt(props.movieId),
          content: trimmedContent
        }, {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          },
          timeout: 15000 // 15秒超时
        });
        
        if (response.data.success) {
          // 保存提交的情感分析结果
          submittedSentiment.value = response.data.comment.sentiment;
          
          // 显示成功对话框
          submitSuccessDialog.value = true;
          
          // 重置表单
          resetForm();
          
          // 通知父组件评论已提交
          emit('comment-submitted', response.data.comment);
          
          ElMessage.success('评论提交成功');
        } else {
          throw new Error(response.data.message || '提交失败');
        }
      } catch (error) {
        console.error('提交评论失败:', error);
        
        if (error.response?.status === 401) {
          ElMessage.error('登录已过期，请重新登录');
          localStorage.removeItem('token');
          router.push('/login');
        } else if (error.response?.status === 403) {
          ElMessage.error('权限不足');
        } else if (error.response?.status === 404) {
          ElMessage.error('电影不存在');
        } else if (error.code === 'ECONNABORTED') {
          ElMessage.error('请求超时，请稍后重试');
        } else {
          ElMessage.error('提交评论失败: ' + (error.response?.data?.message || error.message || '未知错误'));
        }
      } finally {
        submitting.value = false;
      }
    };
    
    // 重置表单
    const resetForm = () => {
      commentForm.content = '';
      realtimeAnalysis.sentiment = '';
      realtimeAnalysis.confidence = 0;
      analyzing.value = false;
      
      // 清除定时器和请求
      if (analysisTimeout) {
        clearTimeout(analysisTimeout);
        analysisTimeout = null;
      }
      
      if (analysisController) {
        analysisController.abort();
        analysisController = null;
      }
      
      if (commentFormRef.value) {
        commentFormRef.value.resetFields();
      }
    };
    
    // 查看所有评论
    const handleViewComments = () => {
      submitSuccessDialog.value = false;
      emit('view-comments');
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
    
    // 辅助函数：获取情感对应的颜色
    const getSentimentColor = (sentiment) => {
      switch (sentiment) {
        case 'positive': return '#67C23A';
        case 'neutral': return '#E6A23C';
        case 'negative': return '#F56C6C';
        default: return '#909399';
      }
    };
    
    // 监听电影ID变化，重置表单
    watch(() => props.movieId, (newId, oldId) => {
      if (newId !== oldId) {
        resetForm();
        commentForm.movie_id = newId;
      }
    });
    
    // 组件挂载时
    onMounted(() => {
      commentForm.movie_id = props.movieId;
      
      // 全局错误处理
      window.addEventListener('error', (event) => {
        console.error('CommentForm全局错误:', event.error);
      });
    });
    
    // 组件卸载时清理资源
    onUnmounted(() => {
      if (analysisTimeout) {
        clearTimeout(analysisTimeout);
      }
      if (analysisController) {
        analysisController.abort();
      }
    });
    
    return {
      commentFormRef,
      commentForm,
      rules,
      submitting,
      analyzing,
      submitSuccessDialog,
      submittedSentiment,
      realtimeAnalysis,
      isLoggedIn,
      canSubmit,
      handleInputChange,
      submitComment,
      resetForm,
      handleViewComments,
      getSentimentType,
      getSentimentLabel,
      getSentimentColor
    };
  }
};
</script>

<style scoped>
.comment-form-container {
  margin-bottom: 30px;
}

.box-card {
  border-radius: 10px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
  transition: all 0.3s ease;
}

.box-card:hover {
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.1);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
  font-size: 16px;
}

.sentiment-preview {
  padding: 12px;
  border-radius: 8px;
  background-color: #f8f9fa;
  border-left: 4px solid #dcdfe6;
  transition: all 0.3s ease;
}

.analyzing-status {
  padding: 12px;
  border-radius: 8px;
  background-color: #f0f9ff;
  border-left: 4px solid #409EFF;
  color: #409EFF;
}

.character-count {
  color: #909399;
  font-size: 14px;
}

.character-count.text-danger {
  color: #F56C6C;
}

.login-tip {
  margin-top: 15px;
}

.login-link {
  text-decoration: none;
}

.default-account-tip {
  padding: 5px;
  background-color: #f5f7fa;
  border-radius: 4px;
  border: 1px solid #e4e7ed;
}

.success-icon {
  font-size: 48px;
  color: #67C23A;
}

.confidence-text {
  color: #606266;
  font-size: 14px;
}

/* 添加动画效果 */
.el-button {
  transition: all 0.2s ease;
}

.el-button:hover:not([disabled]) {
  transform: translateY(-2px);
}

.form-actions {
  margin-top: 15px;
}

/* 辅助类 */
.d-flex {
  display: flex;
}

.align-items-center {
  align-items: center;
}

.justify-content-between {
  justify-content: space-between;
}

.me-1 {
  margin-right: 0.25rem;
}

.me-2 {
  margin-right: 0.5rem;
}

.me-3 {
  margin-right: 0.75rem;
}

.ms-2 {
  margin-left: 0.5rem;
}

.ms-3 {
  margin-left: 0.75rem;
}

.mt-2 {
  margin-top: 0.5rem;
}

.mt-3 {
  margin-top: 0.75rem;
}

.mb-3 {
  margin-bottom: 0.75rem;
}

.text-center {
  text-align: center;
}

.text-muted {
  color: #6c757d;
}

.py-4 {
  padding-top: 1rem;
  padding-bottom: 1rem;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .form-actions .d-flex {
    flex-direction: column;
    gap: 10px;
  }
  
  .character-count {
    text-align: center;
  }
}
</style>