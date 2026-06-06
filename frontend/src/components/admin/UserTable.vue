<template>
  <div class="user-table-container">
    <!-- 标题和搜索区域 -->
    <div class="header-section mb-4">
      <div class="d-flex justify-content-between align-items-center">
        <h3 class="mb-0">
          <i class="fas fa-users me-2"></i>用户管理
        </h3>
        <div class="search-box">
          <el-input
            v-model="searchQuery"
            placeholder="搜索用户名..."
            prefix-icon="el-icon-search"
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

    <!-- 用户统计卡片 -->
    <div class="stats-cards mb-4">
      <div class="row">
        <div class="col-md-4">
          <div class="card animate__animated animate__fadeIn">
            <div class="card-body d-flex align-items-center">
              <div class="icon-box bg-primary text-white">
                <i class="fas fa-users"></i>
              </div>
              <div class="ms-3">
                <h5 class="card-title mb-0">总用户数</h5>
                <h3 class="mb-0">{{ users.length }}</h3>
              </div>
            </div>
          </div>
        </div>
        <div class="col-md-4">
          <div class="card animate__animated animate__fadeIn animate__delay-1s">
            <div class="card-body d-flex align-items-center">
              <div class="icon-box bg-success text-white">
                <i class="fas fa-user-shield"></i>
              </div>
              <div class="ms-3">
                <h5 class="card-title mb-0">管理员</h5>
                <h3 class="mb-0">{{ adminCount }}</h3>
              </div>
            </div>
          </div>
        </div>
        <div class="col-md-4">
          <div class="card animate__animated animate__fadeIn animate__delay-2s">
            <div class="card-body d-flex align-items-center">
              <div class="icon-box bg-info text-white">
                <i class="fas fa-user"></i>
              </div>
              <div class="ms-3">
                <h5 class="card-title mb-0">普通用户</h5>
                <h3 class="mb-0">{{ regularUserCount }}</h3>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 用户表格 -->
    <el-card class="box-card animate__animated animate__fadeInUp">
      <template #header>
        <div class="card-header d-flex justify-content-between align-items-center">
          <span>用户列表</span>
          <el-button type="primary" size="small" @click="refreshUsers">
            <i class="fas fa-sync-alt me-1"></i>刷新
          </el-button>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="filteredUsers"
        stripe
        style="width: 100%"
        :header-cell-style="{ background: '#f5f7fa', color: '#606266' }"
      >
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户名" min-width="150">
          <template #default="scope">
            <div class="d-flex align-items-center">
              <div class="avatar-circle" :style="{ backgroundColor: getAvatarColor(scope.row.username) }">
                {{ getInitials(scope.row.username) }}
              </div>
              <span class="ms-2">{{ scope.row.username }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="role" label="角色" width="120">
          <template #default="scope">
            <el-tag :type="scope.row.role === 'admin' ? 'danger' : 'success'">
              {{ scope.row.role === 'admin' ? '管理员' : '普通用户' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="scope">
            <el-switch
              v-model="scope.row.active"
              :disabled="scope.row.role === 'admin' || currentUser.id === scope.row.id"
              @change="handleStatusChange(scope.row)"
            />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="scope">
            <el-button
              size="small"
              type="primary"
              @click="handleEdit(scope.row)"
              :disabled="currentUser.id === scope.row.id"
            >
              <i class="fas fa-edit"></i>
            </el-button>
            <el-button
              size="small"
              type="danger"
              @click="handleDelete(scope.row)"
              :disabled="scope.row.role === 'admin' || currentUser.id === scope.row.id"
            >
              <i class="fas fa-trash-alt"></i>
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container d-flex justify-content-end mt-3">
        <el-pagination
          background
          layout="prev, pager, next"
          :total="filteredUsers.length"
          :page-size="pageSize"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 编辑用户对话框 -->
    <el-dialog
      v-model="dialogVisible"
      title="编辑用户"
      width="30%"
      :before-close="handleDialogClose"
    >
      <el-form :model="editForm" label-width="80px">
        <el-form-item label="用户名">
          <el-input v-model="editForm.username" disabled />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="editForm.role" placeholder="请选择角色">
            <el-option label="管理员" value="admin" />
            <el-option label="普通用户" value="user" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="editForm.active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" @click="saveUserChanges">确定</el-button>
        </span>
      </template>
    </el-dialog>

    <!-- 确认删除对话框 -->
    <el-dialog
      v-model="deleteDialogVisible"
      title="确认删除"
      width="30%"
    >
      <p>确定要删除用户 <strong>{{ userToDelete?.username }}</strong> 吗？此操作不可逆。</p>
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
import axios from 'axios';
import { ElMessage, ElMessageBox } from 'element-plus';

export default {
  name: 'UserTable',
  setup() {
    // 状态变量
    const users = ref([]);
    const loading = ref(true);
    const searchQuery = ref('');
    const currentPage = ref(1);
    const pageSize = ref(10);
    const dialogVisible = ref(false);
    const deleteDialogVisible = ref(false);
    const editForm = reactive({
      id: null,
      username: '',
      role: '',
      active: true
    });
    const userToDelete = ref(null);
    
    // 获取当前用户信息
    const currentUser = computed(() => {
      const userStr = localStorage.getItem('user');
      return userStr ? JSON.parse(userStr) : { id: null, role: '' };
    });

    // 计算属性
    const adminCount = computed(() => {
      return users.value.filter(user => user.role === 'admin').length;
    });

    const regularUserCount = computed(() => {
      return users.value.filter(user => user.role === 'user').length;
    });

    const filteredUsers = computed(() => {
      if (!searchQuery.value) {
        return users.value;
      }
      
      return users.value.filter(user => 
        user.username.toLowerCase().includes(searchQuery.value.toLowerCase())
      );
    });

    // 方法
    const fetchUsers = async () => {
      loading.value = true;
      try {
        const response = await axios.get('/api/users');
        if (response.data.success) {
          // 添加active属性，默认为true
          users.value = response.data.users.map(user => ({
            ...user,
            active: true
          }));
        } else {
          ElMessage.error(response.data.message || '获取用户列表失败');
        }
      } catch (error) {
        ElMessage.error('获取用户列表失败: ' + (error.response?.data?.message || error.message));
      } finally {
        loading.value = false;
      }
    };

    const refreshUsers = () => {
      fetchUsers();
    };

    const handleSearch = () => {
      currentPage.value = 1;
    };

    const handleCurrentChange = (val) => {
      currentPage.value = val;
    };

    const handleStatusChange = (user) => {
      ElMessage({
        type: 'success',
        message: `用户 ${user.username} 状态已${user.active ? '启用' : '禁用'}`
      });
    };

    const handleEdit = (user) => {
      editForm.id = user.id;
      editForm.username = user.username;
      editForm.role = user.role;
      editForm.active = user.active;
      dialogVisible.value = true;
    };

    const handleDelete = (user) => {
      userToDelete.value = user;
      deleteDialogVisible.value = true;
    };

    const saveUserChanges = async () => {
      try {
        // 这里应该调用API更新用户信息
        // 由于后端API尚未实现，这里只是模拟成功
        const userIndex = users.value.findIndex(u => u.id === editForm.id);
        if (userIndex !== -1) {
          users.value[userIndex].role = editForm.role;
          users.value[userIndex].active = editForm.active;
          
          ElMessage({
            type: 'success',
            message: '用户信息更新成功'
          });
        }
        dialogVisible.value = false;
      } catch (error) {
        ElMessage.error('更新用户信息失败: ' + error.message);
      }
    };

    const confirmDelete = async () => {
      try {
        // 这里应该调用API删除用户
        // 由于后端API尚未实现，这里只是模拟成功
        users.value = users.value.filter(u => u.id !== userToDelete.value.id);
        
        ElMessage({
          type: 'success',
          message: `用户 ${userToDelete.value.username} 已删除`
        });
        
        deleteDialogVisible.value = false;
        userToDelete.value = null;
      } catch (error) {
        ElMessage.error('删除用户失败: ' + error.message);
      }
    };

    const handleDialogClose = () => {
      dialogVisible.value = false;
    };

    // 辅助函数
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
      fetchUsers();
    });

    return {
      users,
      loading,
      searchQuery,
      currentPage,
      pageSize,
      dialogVisible,
      deleteDialogVisible,
      editForm,
      userToDelete,
      currentUser,
      adminCount,
      regularUserCount,
      filteredUsers,
      refreshUsers,
      handleSearch,
      handleCurrentChange,
      handleStatusChange,
      handleEdit,
      handleDelete,
      saveUserChanges,
      confirmDelete,
      handleDialogClose,
      getInitials,
      getAvatarColor
    };
  }
};
</script>

<style scoped>
.user-table-container {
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
</style>