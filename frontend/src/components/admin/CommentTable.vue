<template>
  <div class="comment-table-container">
    <!-- 标题和搜索区域 -->
    <div class="header-section mb-4">
      <div class="d-flex justify-content-between align-items-center">
        <h3 class="mb-0">
          <i class="fas fa-comments me-2"></i>评论管理
        </h3>
        <div class="search-box">
          <el-input
            v-model="searchQuery"
            placeholder="搜索评论内容..."
            clearable
            @input="handleSearch"
          >
            <template #prefix>
              <i class="fas fa-search"></i>
            </template>
          </el-input>
        </div>
      </div>
    </div>

    <!-- 评论统计卡片 -->
    <div class="stats-cards mb-4">
      <div class="row">
        <div class="col-md-3">
          <div class="card animate__animated animate__fadeIn">
            <div class="card-body d-flex align-items-center">
              <div class="icon-box bg-primary text-white">
                <i class="fas fa-comments"></i>
              </div>
              <div class="ms-3">
                <h5 class="card-title mb-0">总评论数</h5>
                <h3 class="mb-0">{{ comments.length }}</h3>
              </div>
            </div>
          </div>
        </div>
        <div class="col-md-3">
          <div class="card animate__animated animate__fadeIn animate__delay-1s">
            <div class="card-body d-flex align-items-center">
              <div class="icon-box bg-success text-white">
                <i class="fas fa-smile"></i>
              </div>
              <div class="ms-3">
                <h5 class="card-title mb-0">正面评论</h5>
                <h3 class="mb-0">{{ positiveCount }}</h3>
              </div>
            </div>
          </div>
        </div>
        <div class="col-md-3">
          <div class="card animate__animated animate__fadeIn animate__delay-2s">
            <div class="card-body d-flex align-items-center">
              <div class="icon-box bg-warning text-white">
                <i class="fas fa-meh"></i>
              </div>
              <div class="ms-3">
                <h5 class="card-title mb-0">中性评论</h5>
                <h3 class="mb-0">{{ neutralCount }}</h3>
              </div>
            </div>
          </div>
        </div>
        <div class="col-md-3">
          <div class="card animate__animated animate__fadeIn animate__delay-3s">
            <div class="card-body d-flex align-items-center">
              <div class="icon-box bg-danger text-white">
                <i class="fas fa-frown"></i>
              </div>
              <div class="ms-3">
                <h5 class="card-title mb-0">负面评论</h5>
                <h3 class="mb-0">{{ negativeCount }}</h3>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 筛选器 -->
    <div class="filters mb-4">
      <el-row :gutter="20">
        <el-col :span="8">
          <el-select
            v-model="movieFilter"
            placeholder="按电影筛选"
            clearable
            style="width: 100%"
            @change="handleFilterChange"
          >
            <el-option
              v-for="movie in movies"
              :key="movie.id"
              :label="movie.title"
              :value="movie.id"
            />
          </el-select>
        </el-col>
        <el-col :span="8">
          <el-select
            v-model="sentimentFilter"
            placeholder="按情感筛选"
            clearable
            style="width: 100%"
            @change="handleFilterChange"
          >
            <el-option label="正面评论" value="positive" />
            <el-option label="中性评论" value="neutral" />
            <el-option label="负面评论" value="negative" />
          </el-select>
        </el-col>
        <el-col :span="8">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            style="width: 100%"
            @change="handleFilterChange"
          />
        </el-col>
      </el-row>
    </div>

    <!-- 评论表格 -->
    <el-card class="box-card animate__animated animate__fadeInUp">
      <template #header>
        <div class="card-header d-flex justify-content-between align-items-center">
          <span>评论列表</span>
          <div>
            <el-button
              type="danger"
              size="small"
              :disabled="selectedComments.length === 0"
              @click="handleBatchDelete"
            >
              <i class="fas fa-trash-alt me-1"></i>批量删除
            </el-button>
            <el-button type="primary" size="small" @click="refreshComments">
              <i class="fas fa-sync-alt me-1"></i>刷新
            </el-button>
          </div>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="paginatedComments"
        stripe
        style="width: 100%"
        :header-cell-style="{ background: '#f5f7fa', color: '#606266' }"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户" width="120">
          <template #default="scope">
            <div class="d-flex align-items-center">
              <div class="avatar-circle" :style="{ backgroundColor: getAvatarColor(scope.row.username) }">
                {{ getInitials(scope.row.username) }}
              </div>
              <span class="ms-2">{{ scope.row.username }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="movie_title" label="电影" width="150" />
        <el-table-column prop="content" label="评论内容" min-width="250">
          <template #default="scope">
            <div class="comment-content">
              {{ scope.row.content }}
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="sentiment" label="情感" width="100">
          <template #default="scope">
            <el-tag
              :type="getSentimentType(scope.row.sentiment)"
              effect="dark"
            >
              {{ getSentimentLabel(scope.row.sentiment) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="timestamp" label="时间" width="180" />
        <el-table-column label="操作" width="120">
          <template #default="scope">
            <el-button
              size="small"
              type="danger"
              @click="handleDelete(scope.row)"
            >
              <i class="fas fa-trash-alt"></i>
            </el-button>
            <el-button
              size="small"
              type="primary"
              @click="handleView(scope.row)"
            >
              <i class="fas fa-eye"></i>
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container d-flex justify-content-end mt-3">
        <el-pagination
          background
          layout="prev, pager, next"
          :total="filteredComments.length"
          :page-size="pageSize"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 查看评论详情对话框 -->
    <el-dialog
      v-model="viewDialogVisible"
      title="评论详情"
      width="50%"
    >
      <div v-if="currentComment" class="comment-detail">
        <div class="mb-3">
          <strong>用户：</strong> {{ currentComment.username }}
        </div>
        <div class="mb-3">
          <strong>电影：</strong> {{ currentComment.movie_title }}
        </div>
        <div class="mb-3">
          <strong>评论内容：</strong>
          <p class="mt-2 p-3 bg-light rounded">{{ currentComment.content }}</p>
        </div>
        <div class="mb-3">
          <strong>情感分析：</strong>
          <el-tag
            :type="getSentimentType(currentComment.sentiment)"
            effect="dark"
            class="ms-2"
          >
            {{ getSentimentLabel(currentComment.sentiment) }}
          </el-tag>
        </div>
        <div class="mb-3">
          <strong>评论时间：</strong> {{ currentComment.timestamp }}
        </div>
      </div>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="viewDialogVisible = false">关闭</el-button>
          <el-button type="danger" @click="handleDeleteFromDialog">删除评论</el-button>
        </span>
      </template>
    </el-dialog>

    <!-- 确认删除对话框 -->
    <el-dialog
      v-model="deleteDialogVisible"
      title="确认删除"
      width="30%"
    >
      <p>确定要删除选中的 <strong>{{ selectedComments.length }}</strong> 条评论吗？此操作不可逆。</p>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="deleteDialogVisible = false">取消</el-button>
          <el-button type="danger" @click="confirmDelete">确定删除</el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, computed, onMounted, reactive } from 'vue';
import { ElMessage, ElMessageBox } from 'element-plus';
import commentApi from '@/api/comment.js';
import movieApi from '@/api/movie.js';

export default {
  name: 'CommentTable',
  setup() {
    // 状态变量
    const comments = ref([]);
    const movies = ref([]);
    const loading = ref(true);
    const searchQuery = ref('');
    const currentPage = ref(1);
    const pageSize = ref(10);
    const viewDialogVisible = ref(false);
    const deleteDialogVisible = ref(false);
    const currentComment = ref(null);
    const selectedComments = ref([]);
    const movieFilter = ref('');
    const sentimentFilter = ref('');
    const dateRange = ref([]);

    // 计算属性
    const positiveCount = computed(() => {
      return comments.value.filter(comment => comment.sentiment === 'positive').length;
    });

    const neutralCount = computed(() => {
      return comments.value.filter(comment => comment.sentiment === 'neutral').length;
    });

    const negativeCount = computed(() => {
      return comments.value.filter(comment => comment.sentiment === 'negative').length;
    });

    const filteredComments = computed(() => {
      let result = comments.value;
      
      // 搜索过滤
      if (searchQuery.value) {
        result = result.filter(comment => 
          comment.content.toLowerCase().includes(searchQuery.value.toLowerCase()) ||
          comment.username.toLowerCase().includes(searchQuery.value.toLowerCase()) ||
          comment.movie_title.toLowerCase().includes(searchQuery.value.toLowerCase())
        );
      }
      
      // 电影过滤
      if (movieFilter.value) {
        result = result.filter(comment => comment.movie_id === movieFilter.value);
      }
      
      // 情感过滤
      if (sentimentFilter.value) {
        result = result.filter(comment => comment.sentiment === sentimentFilter.value);
      }
      
      // 日期范围过滤
      if (dateRange.value && dateRange.value.length === 2) {
        const startDate = new Date(dateRange.value[0]);
        const endDate = new Date(dateRange.value[1]);
        endDate.setHours(23, 59, 59, 999); // 设置为当天结束时间
        
        result = result.filter(comment => {
          const commentDate = new Date(comment.timestamp);
          return commentDate >= startDate && commentDate <= endDate;
        });
      }
      
      return result;
    });

    const paginatedComments = computed(() => {
      const start = (currentPage.value - 1) * pageSize.value;
      const end = start + pageSize.value;
      return filteredComments.value.slice(start, end);
    });

    // 方法
    const fetchComments = async () => {
      loading.value = true;
      try {
        const fetchedComments = await commentApi.getComments();
        comments.value = fetchedComments;
      } catch (error) {
        ElMessage.error('获取评论列表失败: ' + error.message);
      } finally {
        loading.value = false;
      }
    };

    const fetchMovies = async () => {
      try {
        const response = await movieApi.getMovies();
        if (response && response.movies) {
          movies.value = response.movies;
        }
      } catch (error) {
        ElMessage.error('获取电影列表失败: ' + error.message);
      }
    };

    const refreshComments = () => {
      fetchComments();
    };

    const handleSearch = () => {
      currentPage.value = 1;
    };

    const handleFilterChange = () => {
      currentPage.value = 1;
    };

    const handleCurrentChange = (val) => {
      currentPage.value = val;
    };

    const handleSelectionChange = (selection) => {
      selectedComments.value = selection;
    };

    const handleDelete = (comment) => {
      currentComment.value = comment;
      ElMessageBox.confirm(
        `确定要删除用户 ${comment.username} 对电影 ${comment.movie_title} 的评论吗？`,
        '确认删除',
        {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        }
      ).then(() => {
        deleteComment(comment.id);
      }).catch(() => {
        // 取消删除
      });
    };

    const handleView = (comment) => {
      currentComment.value = comment;
      viewDialogVisible.value = true;
    };

    const handleDeleteFromDialog = () => {
      if (currentComment.value) {
        deleteComment(currentComment.value.id);
        viewDialogVisible.value = false;
      }
    };

    const handleBatchDelete = () => {
      if (selectedComments.value.length > 0) {
        deleteDialogVisible.value = true;
      }
    };

    const confirmDelete = async () => {
      try {
        const promises = selectedComments.value.map(comment => 
          commentApi.deleteComment(comment.id)
        );
        
        await Promise.all(promises);
        
        ElMessage({
          type: 'success',
          message: `成功删除 ${selectedComments.value.length} 条评论`
        });
        
        // 从列表中移除已删除的评论
        const deletedIds = selectedComments.value.map(comment => comment.id);
        comments.value = comments.value.filter(comment => !deletedIds.includes(comment.id));
        
        deleteDialogVisible.value = false;
        selectedComments.value = [];
      } catch (error) {
        ElMessage.error('批量删除评论失败: ' + error.message);
      }
    };

    const deleteComment = async (commentId) => {
      try {
        await commentApi.deleteComment(commentId);
        
        ElMessage({
          type: 'success',
          message: '评论删除成功'
        });
        
        // 从列表中移除已删除的评论
        comments.value = comments.value.filter(comment => comment.id !== commentId);
      } catch (error) {
        ElMessage.error('删除评论失败: ' + error.message);
      }
    };

    // 辅助函数
    const getSentimentType = (sentiment) => {
      switch (sentiment) {
        case 'positive': return 'success';
        case 'neutral': return 'warning';
        case 'negative': return 'danger';
        default: return 'info';
      }
    };

    const getSentimentLabel = (sentiment) => {
      switch (sentiment) {
        case 'positive': return '正面';
        case 'neutral': return '中性';
        case 'negative': return '负面';
        default: return '未知';
      }
    };

    const getInitials = (name) => {
      return name ? name.charAt(0).toUpperCase() : '?';
    };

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

    // 生命周期钩子
    onMounted(() => {
      fetchComments();
      fetchMovies();
    });

    return {
      comments,
      movies,
      loading,
      searchQuery,
      currentPage,
      pageSize,
      viewDialogVisible,
      deleteDialogVisible,
      currentComment,
      selectedComments,
      movieFilter,
      sentimentFilter,
      dateRange,
      positiveCount,
      neutralCount,
      negativeCount,
      filteredComments,
      paginatedComments,
      refreshComments,
      handleSearch,
      handleFilterChange,
      handleCurrentChange,
      handleSelectionChange,
      handleDelete,
      handleView,
      handleDeleteFromDialog,
      handleBatchDelete,
      confirmDelete,
      getSentimentType,
      getSentimentLabel,
      getInitials,
      getAvatarColor
    };
  }
};
</script>

<style scoped>
.comment-table-container {
  padding: 20px;
}

.header-section {
  margin-bottom: 20px;
}

.search-box {
  width: 250px;
}

.icon-box {
  width: 50px;
  height: 50px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
}

.avatar-circle {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
}

.comment-content {
  max-height: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
}

.card {
  transition: all 0.3s ease;
  border-radius: 10px;
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
}

.card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 15px rgba(0, 0, 0, 0.1);
}

.box-card {
  margin-bottom: 20px;
  border-radius: 10px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
}

.pagination-container {
  margin-top: 20px;
}

/* 添加动画效果 */
.el-table {
  transition: all 0.3s ease;
}

.el-table:hover {
  box-shadow: 0 5px 15px rgba(0, 0, 0, 0.08);
}

.el-button {
  transition: all 0.2s ease;
}

.el-button:hover:not([disabled]) {
  transform: translateY(-2px);
}

.filters {
  margin-bottom: 20px;
}

.comment-detail {
  line-height: 1.6;
}
</style>