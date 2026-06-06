<template>
  <div class="run-button-container">
    <!-- 运行按钮 -->
    <el-button
      type="primary"
      size="large"
      :loading="isRunning"
      :disabled="isRunning || !canRun"
      @click="handleRunClick"
      class="run-button animate__animated animate__pulse"
    >
      <i class="fas fa-play me-2" v-if="!isRunning"></i>
      <i class="fas fa-spinner fa-spin me-2" v-if="isRunning"></i>
      {{ buttonText }}
    </el-button>

    <!-- 停止按钮 -->
    <el-button
      v-if="isRunning"
      type="danger"
      size="large"
      @click="handleStopClick"
      :loading="isStopping"
      class="stop-button ms-2 animate__animated animate__fadeIn"
    >
      <i class="fas fa-stop me-2"></i>
      停止任务
    </el-button>

    <!-- 进度显示 -->
    <div v-if="isRunning && progress > 0" class="progress-container mt-3">
      <el-progress
        :percentage="progress"
        :status="progressStatus"
        :stroke-width="8"
        class="animate__animated animate__fadeIn"
      >
        <template #default="{ percentage }">
          <span class="progress-text">{{ percentage }}%</span>
        </template>
      </el-progress>
      <p class="progress-message mt-2">{{ progressMessage }}</p>
    </div>

    <!-- 任务状态信息 -->
    <div v-if="taskInfo" class="task-info mt-3 animate__animated animate__fadeIn">
      <el-card class="task-card" shadow="hover">
        <div class="task-header">
          <h4 class="task-title">
            <i class="fas fa-tasks me-2"></i>任务状态
          </h4>
          <el-tag :type="taskStatusType" size="small">
            {{ taskStatusText }}
          </el-tag>
        </div>
        <div class="task-details">
          <p><strong>任务ID：</strong>{{ taskInfo.task_id }}</p>
          <p v-if="taskInfo.start_time"><strong>开始时间：</strong>{{ formatTime(taskInfo.start_time) }}</p>
          <p v-if="taskInfo.duration"><strong>运行时长：</strong>{{ formatDuration(taskInfo.duration) }}</p>
          <p v-if="taskInfo.message"><strong>状态消息：</strong>{{ taskInfo.message }}</p>
          <p v-if="taskInfo.error" class="error-message">
            <strong>错误信息：</strong>{{ taskInfo.error }}
          </p>
        </div>
      </el-card>
    </div>

    <!-- 错误提示对话框 -->
    <el-dialog
      v-model="errorDialogVisible"
      title="运行错误"
      width="50%"
      :close-on-click-modal="false"
    >
      <div class="error-dialog-content">
        <div class="error-icon text-center mb-3">
          <i class="fas fa-exclamation-triangle text-warning" style="font-size: 3rem;"></i>
        </div>
        <h4 class="text-center mb-3">任务执行失败</h4>
        <p class="text-center text-muted mb-3">{{ errorMessage }}</p>
        <div v-if="errorDetails" class="error-details">
          <el-collapse>
            <el-collapse-item title="错误详情" name="details">
              <pre class="error-stack">{{ errorDetails }}</pre>
            </el-collapse-item>
          </el-collapse>
        </div>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="errorDialogVisible = false">关闭</el-button>
          <el-button type="primary" @click="retryRun">重试</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import axios from 'axios';

export default {
  name: 'RunButton',
  props: {
    // 是否禁用按钮
    disabled: {
      type: Boolean,
      default: false
    },
    // 自定义按钮文本
    customText: {
      type: String,
      default: ''
    },
    // 任务类型
    taskType: {
      type: String,
      default: 'analysis'
    },
    // 任务参数
    taskParams: {
      type: Object,
      default: () => ({})
    }
  },
  emits: ['task-start', 'task-complete', 'task-error', 'task-progress'],
  setup(props, { emit }) {
    // 响应式数据
    const isRunning = ref(false);
    const isStopping = ref(false);
    const progress = ref(0);
    const progressMessage = ref('');
    const taskInfo = ref(null);
    const errorDialogVisible = ref(false);
    const errorMessage = ref('');
    const errorDetails = ref('');
    
    // 定时器
    let statusTimer = null;
    let progressTimer = null;
    
    // 计算属性
    const canRun = computed(() => {
      return !props.disabled && !isRunning.value && !isStopping.value;
    });
    
    const buttonText = computed(() => {
      if (props.customText) {
        return props.customText;
      }
      if (isRunning.value) {
        return '运行中...';
      }
      return '开始运行';
    });
    
    const progressStatus = computed(() => {
      if (taskInfo.value?.error) {
        return 'exception';
      }
      if (progress.value === 100) {
        return 'success';
      }
      return 'active';
    });
    
    const taskStatusType = computed(() => {
      if (!taskInfo.value) return 'info';
      if (taskInfo.value.error) return 'danger';
      if (taskInfo.value.running) return 'warning';
      if (progress.value === 100) return 'success';
      return 'info';
    });
    
    const taskStatusText = computed(() => {
      if (!taskInfo.value) return '未知';
      if (taskInfo.value.error) return '失败';
      if (taskInfo.value.running) return '运行中';
      if (progress.value === 100) return '已完成';
      return '已停止';
    });
    
    // 处理运行按钮点击
    const handleRunClick = async () => {
      try {
        console.log('RunButton: 开始执行运行任务');
        
        // 验证用户权限
        const token = localStorage.getItem('token');
        if (!token) {
          ElMessage.error('请先登录后再执行任务');
          return;
        }
        
        // 确认对话框
        const confirmResult = await ElMessageBox.confirm(
          '确定要开始执行分析任务吗？这可能需要几分钟时间。',
          '确认执行',
          {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
          }
        ).catch(() => {
          console.log('用户取消了任务执行');
          return false;
        });
        
        if (!confirmResult) {
          return;
        }
        
        // 重置状态
        resetTaskState();
        isRunning.value = true;
        
        // 生成任务ID
        const taskId = `task_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
        
        console.log(`RunButton: 发起运行请求，任务ID: ${taskId}`);
        
        // 发起运行请求
        const response = await axios.post('/api/run', {
          task_id: taskId,
          task_type: props.taskType,
          params: props.taskParams
        }, {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          },
          timeout: 30000 // 30秒超时
        });
        
        console.log('RunButton: 运行请求响应', response.data);
        
        if (response.data.success) {
          // 任务启动成功
          taskInfo.value = {
            task_id: taskId,
            running: true,
            start_time: new Date().toISOString(),
            message: '任务已启动'
          };
          
          ElMessage.success('任务已启动，正在执行中...');
          emit('task-start', { taskId, taskInfo: taskInfo.value });
          
          // 开始监控任务状态
          startStatusMonitoring();
          
        } else {
          throw new Error(response.data.message || '启动任务失败');
        }
        
      } catch (error) {
        console.error('RunButton: 运行任务失败', error);
        handleRunError(error);
      }
    };
    
    // 处理停止按钮点击
    const handleStopClick = async () => {
      try {
        console.log('RunButton: 停止任务请求');
        
        const confirmResult = await ElMessageBox.confirm(
          '确定要停止当前任务吗？',
          '确认停止',
          {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
          }
        ).catch(() => false);
        
        if (!confirmResult) {
          return;
        }
        
        isStopping.value = true;
        
        const token = localStorage.getItem('token');
        const response = await axios.post('/api/run/stop', {}, {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          },
          timeout: 10000
        });
        
        if (response.data.success) {
          ElMessage.success('任务已停止');
          stopStatusMonitoring();
          resetTaskState();
        } else {
          throw new Error(response.data.message || '停止任务失败');
        }
        
      } catch (error) {
        console.error('RunButton: 停止任务失败', error);
        ElMessage.error('停止任务失败: ' + (error.response?.data?.message || error.message));
      } finally {
        isStopping.value = false;
      }
    };
    
    // 开始状态监控
    const startStatusMonitoring = () => {
      console.log('RunButton: 开始状态监控');
      
      // 清除现有定时器
      stopStatusMonitoring();
      
      // 立即检查一次状态
      checkTaskStatus();
      
      // 每2秒检查一次状态
      statusTimer = setInterval(() => {
        checkTaskStatus();
      }, 2000);
    };
    
    // 停止状态监控
    const stopStatusMonitoring = () => {
      if (statusTimer) {
        clearInterval(statusTimer);
        statusTimer = null;
      }
      if (progressTimer) {
        clearInterval(progressTimer);
        progressTimer = null;
      }
    };
    
    // 检查任务状态
    const checkTaskStatus = async () => {
      try {
        const token = localStorage.getItem('token');
        if (!token) {
          console.warn('RunButton: 缺少认证令牌，停止状态监控');
          stopStatusMonitoring();
          return;
        }
        
        const response = await axios.get('/api/run/status', {
          headers: {
            'Authorization': `Bearer ${token}`
          },
          timeout: 5000
        });
        
        if (response.data.success && response.data.task_status) {
          const status = response.data.task_status;
          
          // 更新任务信息
          taskInfo.value = {
            ...taskInfo.value,
            ...status
          };
          
          // 更新进度
          if (status.progress !== undefined) {
            progress.value = status.progress;
            emit('task-progress', { progress: status.progress, message: status.message });
          }
          
          // 更新进度消息
          if (status.message) {
            progressMessage.value = status.message;
          }
          
          // 检查任务是否完成
          if (!status.running) {
            console.log('RunButton: 任务已完成或停止');
            isRunning.value = false;
            stopStatusMonitoring();
            
            if (status.error) {
              // 任务失败
              handleTaskError(status.error);
              emit('task-error', { error: status.error, taskInfo: taskInfo.value });
            } else if (status.progress === 100) {
              // 任务成功完成
              ElMessage.success('任务执行完成！');
              emit('task-complete', { taskInfo: taskInfo.value });
            }
          }
        }
        
      } catch (error) {
        console.error('RunButton: 检查任务状态失败', error);
        
        // 如果是网络错误，继续监控
        if (error.code !== 'ECONNABORTED' && error.response?.status !== 401) {
          // 非超时和非认证错误，停止监控
          stopStatusMonitoring();
          handleRunError(error);
        }
      }
    };
    
    // 处理运行错误
    const handleRunError = (error) => {
      console.error('RunButton: 处理运行错误', error);
      
      isRunning.value = false;
      isStopping.value = false;
      stopStatusMonitoring();
      
      let message = '任务执行失败';
      let details = '';
      
      if (error.response) {
        const status = error.response.status;
        const data = error.response.data;
        
        if (status === 401) {
          message = '认证失败，请重新登录';
          ElMessage.error(message);
          return;
        } else if (status === 403) {
          message = '权限不足，无法执行任务';
        } else if (status === 409) {
          message = '已有任务正在运行，请稍后再试';
        } else {
          message = data?.message || `服务器错误 (${status})`;
        }
        
        details = data?.error || error.message;
      } else if (error.code === 'ECONNABORTED') {
        message = '请求超时，请检查网络连接';
      } else {
        message = error.message || '未知错误';
        details = error.stack || '';
      }
      
      errorMessage.value = message;
      errorDetails.value = details;
      errorDialogVisible.value = true;
      
      emit('task-error', { error: message, details, taskInfo: taskInfo.value });
    };
    
    // 处理任务错误
    const handleTaskError = (error) => {
      console.error('RunButton: 任务执行错误', error);
      
      errorMessage.value = '任务执行过程中发生错误';
      errorDetails.value = error;
      errorDialogVisible.value = true;
    };
    
    // 重试运行
    const retryRun = () => {
      errorDialogVisible.value = false;
      setTimeout(() => {
        handleRunClick();
      }, 500);
    };
    
    // 重置任务状态
    const resetTaskState = () => {
      progress.value = 0;
      progressMessage.value = '';
      taskInfo.value = null;
      errorMessage.value = '';
      errorDetails.value = '';
    };
    
    // 格式化时间
    const formatTime = (timeStr) => {
      if (!timeStr) return '未知';
      try {
        const date = new Date(timeStr);
        return date.toLocaleString('zh-CN');
      } catch (error) {
        return timeStr;
      }
    };
    
    // 格式化持续时间
    const formatDuration = (seconds) => {
      if (!seconds || seconds < 0) return '0秒';
      
      const hours = Math.floor(seconds / 3600);
      const minutes = Math.floor((seconds % 3600) / 60);
      const secs = Math.floor(seconds % 60);
      
      if (hours > 0) {
        return `${hours}小时${minutes}分${secs}秒`;
      } else if (minutes > 0) {
        return `${minutes}分${secs}秒`;
      } else {
        return `${secs}秒`;
      }
    };
    
    // 监听props变化
    watch(() => props.disabled, (newVal) => {
      if (newVal && isRunning.value) {
        console.log('RunButton: 组件被禁用，停止当前任务');
        handleStopClick();
      }
    });
    
    // 生命周期钩子
    onMounted(() => {
      console.log('RunButton: 组件已挂载');
      
      // 检查是否有正在运行的任务
      checkTaskStatus();
    });
    
    onUnmounted(() => {
      console.log('RunButton: 组件即将卸载，清理资源');
      stopStatusMonitoring();
    });
    
    return {
      isRunning,
      isStopping,
      progress,
      progressMessage,
      taskInfo,
      errorDialogVisible,
      errorMessage,
      errorDetails,
      canRun,
      buttonText,
      progressStatus,
      taskStatusType,
      taskStatusText,
      handleRunClick,
      handleStopClick,
      retryRun,
      formatTime,
      formatDuration
    };
  }
};
</script>

<style scoped>
.run-button-container {
  padding: 20px;
  text-align: center;
}

.run-button {
  min-width: 150px;
  height: 50px;
  font-size: 16px;
  font-weight: bold;
  border-radius: 25px;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);
  transition: all 0.3s ease;
}

.run-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(64, 158, 255, 0.4);
}

.stop-button {
  min-width: 120px;
  height: 50px;
  font-size: 16px;
  font-weight: bold;
  border-radius: 25px;
  box-shadow: 0 4px 12px rgba(245, 108, 108, 0.3);
  transition: all 0.3s ease;
}

.stop-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(245, 108, 108, 0.4);
}

.progress-container {
  max-width: 500px;
  margin: 0 auto;
}

.progress-text {
  font-weight: bold;
  color: #409eff;
}

.progress-message {
  color: #606266;
  font-size: 14px;
  margin: 0;
}

.task-info {
  max-width: 600px;
  margin: 0 auto;
}

.task-card {
  border-radius: 10px;
  border: none;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.task-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.task-title {
  margin: 0;
  color: #303133;
  font-size: 18px;
}

.task-details {
  text-align: left;
}

.task-details p {
  margin: 8px 0;
  color: #606266;
  font-size: 14px;
}

.error-message {
  color: #f56c6c !important;
}

.error-dialog-content {
  text-align: center;
}

.error-stack {
  background-color: #f8f9fa;
  padding: 15px;
  border-radius: 5px;
  font-size: 12px;
  max-height: 200px;
  overflow-y: auto;
  text-align: left;
  white-space: pre-wrap;
  word-break: break-all;
}

/* 响应式样式 */
@media (max-width: 768px) {
  .run-button-container {
    padding: 15px;
  }
  
  .run-button,
  .stop-button {
    width: 100%;
    margin-bottom: 10px;
  }
  
  .stop-button {
    margin-left: 0 !important;
  }
  
  .task-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }
}

/* 动画增强 */
.run-button.animate__pulse {
  animation-duration: 2s;
  animation-iteration-count: infinite;
}

.progress-container .el-progress {
  transition: all 0.3s ease;
}

.task-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
}
</style>