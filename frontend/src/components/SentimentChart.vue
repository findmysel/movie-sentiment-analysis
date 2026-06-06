<template>
  <div class="sentiment-chart-container">
    <!-- 图表标题和控制区域 -->
    <div class="chart-header mb-4">
      <div class="d-flex justify-content-between align-items-center">
        <h3 class="mb-0">
          <i class="fas fa-chart-line me-2"></i>{{ title || '情感分析图表' }}
        </h3>
        <div class="chart-controls">
          <el-select 
            v-if="showMovieFilter" 
            v-model="selectedMovie" 
            placeholder="选择电影" 
            clearable 
            @change="handleMovieChange"
            size="small"
            class="me-2"
            :loading="moviesLoading"
          >
            <el-option label="全部电影" value="" />
            <el-option 
              v-for="movie in movies" 
              :key="movie.id" 
              :label="movie.title" 
              :value="movie.id" 
            />
          </el-select>
          
          <el-select 
            v-if="showPeriodFilter" 
            v-model="selectedPeriod" 
            placeholder="选择时间段" 
            @change="handlePeriodChange"
            size="small"
          >
            <el-option label="最近7天" :value="7" />
            <el-option label="最近30天" :value="30" />
            <el-option label="最近3个月" :value="90" />
            <el-option label="最近365天" :value="365" />
          </el-select>
          
          <el-button 
            v-if="showRefreshButton" 
            type="primary" 
            size="small" 
            @click="refreshData" 
            :loading="loading"
            class="ms-2"
          >
            <i class="fas fa-sync-alt me-1"></i>刷新
          </el-button>
        </div>
      </div>
    </div>
    
    <!-- 图表容器 -->
    <div class="charts-wrapper">
      <el-row :gutter="20">
        <!-- 情感趋势图 -->
        <el-col :span="chartLayout === 'horizontal' ? 16 : 24" class="mb-4">
          <el-card 
            class="chart-card animate__animated animate__fadeIn" 
            shadow="hover"
            :body-style="{ padding: '0' }"
          >
            <template #header>
              <div class="chart-card-header">
                <span><i class="fas fa-chart-line me-2"></i>情感趋势分析</span>
                <el-tooltip content="显示一段时间内的情感变化趋势" placement="top">
                  <i class="fas fa-question-circle text-muted"></i>
                </el-tooltip>
              </div>
            </template>
            <div v-loading="loading" class="chart-container">
              <div 
                ref="trendChartRef"
                class="chart"
              ></div>
              <div v-if="chartError" class="error-state">
                <i class="fas fa-exclamation-triangle fa-3x text-danger"></i>
                <p class="mt-2">图表加载失败</p>
                <p class="text-muted">请检查网络连接后重试</p>
                <el-button type="primary" size="small" @click="retryLoadChart">
                  <i class="fas fa-redo me-1"></i>重试
                </el-button>
              </div>
              <div v-else-if="!trendData.length && !loading && chartInitialized" class="no-data">
                <i class="fas fa-chart-area fa-3x text-muted"></i>
                <p>暂无趋势数据</p>
                <el-button type="text" @click="refreshData">
                  <i class="fas fa-refresh me-1"></i>重新加载
                </el-button>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <!-- 情感分布饼图 -->
        <el-col :span="chartLayout === 'horizontal' ? 8 : 24" class="mb-4">
          <el-card 
            class="chart-card animate__animated animate__fadeIn animate__delay-1s" 
            shadow="hover"
            :body-style="{ padding: '0' }"
          >
            <template #header>
              <div class="chart-card-header">
                <span><i class="fas fa-chart-pie me-2"></i>情感分布</span>
                <el-tooltip content="显示不同情感类别的分布比例" placement="top">
                  <i class="fas fa-question-circle text-muted"></i>
                </el-tooltip>
              </div>
            </template>
            <div v-loading="loading" class="chart-container">
              <div 
                ref="distributionChartRef"
                class="chart"
              ></div>
              <div v-if="chartError" class="error-state">
                <i class="fas fa-exclamation-triangle fa-3x text-danger"></i>
                <p class="mt-2">图表加载失败</p>
                <p class="text-muted">请检查网络连接后重试</p>
                <el-button type="primary" size="small" @click="retryLoadChart">
                  <i class="fas fa-redo me-1"></i>重试
                </el-button>
              </div>
              <div v-else-if="!hasDistributionData && !loading && chartInitialized" class="no-data">
                <i class="fas fa-chart-pie fa-3x text-muted"></i>
                <p>暂无分布数据</p>
                <el-button type="text" @click="refreshData">
                  <i class="fas fa-refresh me-1"></i>重新加载
                </el-button>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
      
      <!-- 情感统计卡片 -->
      <el-row :gutter="20" class="stats-cards">
        <el-col :xs="24" :sm="8" :md="8" :lg="8" :xl="8" class="mb-4">
          <el-card 
            class="stat-card positive-card animate__animated animate__fadeInUp"
            shadow="hover"
          >
            <div class="stat-content">
              <div class="stat-icon">
                <i class="fas fa-smile"></i>
              </div>
              <div class="stat-info">
                <div class="stat-label">正面评论</div>
                <div class="stat-value">{{ stats.positive || 0 }}</div>
                <div class="stat-percentage" v-if="stats.total > 0">
                  {{ Math.round((stats.positive / stats.total) * 100) }}%
                </div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :xs="24" :sm="8" :md="8" :lg="8" :xl="8" class="mb-4">
          <el-card 
            class="stat-card neutral-card animate__animated animate__fadeInUp animate__delay-1s"
            shadow="hover"
          >
            <div class="stat-content">
              <div class="stat-icon">
                <i class="fas fa-meh"></i>
              </div>
              <div class="stat-info">
                <div class="stat-label">中性评论</div>
                <div class="stat-value">{{ stats.neutral || 0 }}</div>
                <div class="stat-percentage" v-if="stats.total > 0">
                  {{ Math.round((stats.neutral / stats.total) * 100) }}%
                </div>
              </div>
            </div>
          </el-card>
        </el-col>
        
        <el-col :xs="24" :sm="8" :md="8" :lg="8" :xl="8" class="mb-4">
          <el-card 
            class="stat-card negative-card animate__animated animate__fadeInUp animate__delay-2s"
            shadow="hover"
          >
            <div class="stat-content">
              <div class="stat-icon">
                <i class="fas fa-frown"></i>
              </div>
              <div class="stat-info">
                <div class="stat-label">负面评论</div>
                <div class="stat-value">{{ stats.negative || 0 }}</div>
                <div class="stat-percentage" v-if="stats.total > 0">
                  {{ Math.round((stats.negative / stats.total) * 100) }}%
                </div>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue';
import * as echarts from 'echarts';
import { ElMessage } from 'element-plus';

export default {
  name: 'SentimentChart',
  props: {
    // 图表标题
    title: {
      type: String,
      default: ''
    },
    // 是否显示电影筛选器
    showMovieFilter: {
      type: Boolean,
      default: true
    },
    // 是否显示时间段筛选器
    showPeriodFilter: {
      type: Boolean,
      default: true
    },
    // 是否显示刷新按钮
    showRefreshButton: {
      type: Boolean,
      default: true
    },
    // 指定电影ID（如果不需要筛选）
    movieId: {
      type: [Number, String],
      default: null
    },
    // 图表布局：horizontal（水平）或 vertical（垂直）
    chartLayout: {
      type: String,
      default: 'horizontal',
      validator: (value) => ['horizontal', 'vertical'].includes(value)
    }
  },
  setup(props) {
    // 状态变量
    const loading = ref(false);
    const moviesLoading = ref(false);
    const chartError = ref(false);
    const trendData = ref([]);
    const stats = ref({
      positive: 0,
      neutral: 0,
      negative: 0,
      total: 0
    });
    const movies = ref([]);
    const selectedMovie = ref(props.movieId || '');  // 使用空字符串而非null
    const selectedPeriod = ref(90); // 默认90天（过去3个月）
    
    // 图表DOM引用
    const trendChartRef = ref(null);
    const distributionChartRef = ref(null);
    
    // 图表实例
    let trendChart = null;
    let distributionChart = null;
    let resizeObserver = null;
    let chartInitialized = ref(false);
    let networkErrorCount = ref(0);
    
    // 计算属性
    const hasDistributionData = computed(() => {
      return stats.value.total > 0;
    });
    
    // API调用函数
    const apiCall = async (url, options = {}) => {
      try {
        // 检查网络连接
        if (!navigator.onLine) {
          throw new Error('网络连接已断开');
        }
        
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 10000); // 10秒超时
        
        const response = await fetch(url, {
          headers: {
            'Content-Type': 'application/json',
            ...options.headers
          },
          signal: controller.signal,
          ...options
        });
        
        clearTimeout(timeoutId);
        
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const data = await response.json();
        if (!data.success) {
          throw new Error(data.message || '请求失败');
        }
        
        // 重置网络错误计数
        networkErrorCount.value = 0;
        
        return data;
      } catch (error) {
        // 增加网络错误计数
        if (error.name === 'AbortError' || error.message === '网络连接已断开' || !navigator.onLine) {
          networkErrorCount.value++;
        }
        
        console.error('API调用失败:', error);
        throw error;
      }
    };
    
    // 方法：安全地销毁图表
    const safeDisposeChart = (chart) => {
      try {
        if (chart && typeof chart.dispose === 'function') {
          chart.dispose();
        }
      } catch (error) {
        console.error('销毁图表失败:', error);
      }
    };
    
    // 方法：等待DOM元素可用
    const waitForElement = async (elementRef, maxAttempts = 10) => {
      let attempts = 0;
      while (attempts < maxAttempts) {
        if (elementRef.value) {
          return elementRef.value;
        }
        await new Promise(resolve => setTimeout(resolve, 100));
        attempts++;
      }
      throw new Error('DOM元素未找到');
    };
    
    // 方法：初始化趋势图
    const initTrendChart = async () => {
      try {
        safeDisposeChart(trendChart);
        
        const chartDom = await waitForElement(trendChartRef);
        if (!chartDom) {
          console.warn('趋势图容器不存在');
          return false;
        }
        
        // 检查容器尺寸，如果为0则设置默认尺寸
        let rect = chartDom.getBoundingClientRect();
        if (rect.width === 0 || rect.height === 0) {
          // 强制设置容器尺寸
          chartDom.style.width = '100%';
          chartDom.style.height = '310px';
          chartDom.style.minHeight = '310px';
          
          // 等待样式生效
          await new Promise(resolve => setTimeout(resolve, 100));
          rect = chartDom.getBoundingClientRect();
          
          // 如果仍然为0，使用父容器尺寸
          if (rect.width === 0) {
            const parent = chartDom.parentElement;
            if (parent) {
              const parentRect = parent.getBoundingClientRect();
              chartDom.style.width = parentRect.width > 0 ? `${parentRect.width - 40}px` : '500px';
            }
          }
        }
        
        trendChart = echarts.init(chartDom);
        
        const option = {
          tooltip: {
            trigger: 'axis',
            axisPointer: {
              type: 'shadow'
            },
            formatter: function(params) {
              let result = params[0].name + '<br/>';
              params.forEach(param => {
                result += `${param.marker}${param.seriesName}: ${param.value}<br/>`;
              });
              return result;
            }
          },
          legend: {
            data: ['正面', '中性', '负面'],
            bottom: 10
          },
          grid: {
            left: '3%',
            right: '4%',
            bottom: '15%',
            top: '3%',
            containLabel: true
          },
          xAxis: {
            type: 'category',
            data: [],
            axisLabel: {
              rotate: 45,
              interval: 0
            }
          },
          yAxis: {
            type: 'value',
            name: '评论数量',
            minInterval: 1
          },
          series: [
            {
              name: '正面',
              type: 'bar',
              stack: 'total',
              emphasis: {
                focus: 'series'
              },
              itemStyle: {
                color: '#67C23A'
              },
              data: []
            },
            {
              name: '中性',
              type: 'bar',
              stack: 'total',
              emphasis: {
                focus: 'series'
              },
              itemStyle: {
                color: '#E6A23C'
              },
              data: []
            },
            {
              name: '负面',
              type: 'bar',
              stack: 'total',
              emphasis: {
                focus: 'series'
              },
              itemStyle: {
                color: '#F56C6C'
              },
              data: []
            }
          ]
        };
        
        trendChart.setOption(option);
        
        // 添加错误处理
        trendChart.on('error', (error) => {
          console.error('趋势图渲染错误:', error);
          chartError.value = true;
        });
        
        return true;
      } catch (error) {
        console.error('初始化趋势图失败:', error);
        chartError.value = true;
        return false;
      }
    };
    
    // 方法：初始化分布图
    const initDistributionChart = async () => {
      try {
        safeDisposeChart(distributionChart);
        
        const chartDom = await waitForElement(distributionChartRef);
        if (!chartDom) {
          console.warn('分布图容器不存在');
          return false;
        }
        
        // 检查容器尺寸，如果为0则设置默认尺寸
        let rect = chartDom.getBoundingClientRect();
        if (rect.width === 0 || rect.height === 0) {
          // 强制设置容器尺寸
          chartDom.style.width = '100%';
          chartDom.style.height = '310px';
          chartDom.style.minHeight = '310px';
          
          // 等待样式生效
          await new Promise(resolve => setTimeout(resolve, 100));
          rect = chartDom.getBoundingClientRect();
          
          // 如果仍然为0，使用父容器尺寸
          if (rect.width === 0) {
            const parent = chartDom.parentElement;
            if (parent) {
              const parentRect = parent.getBoundingClientRect();
              chartDom.style.width = parentRect.width > 0 ? `${parentRect.width - 40}px` : '300px';
            }
          }
        }
        
        distributionChart = echarts.init(chartDom);
        
        const option = {
          tooltip: {
            trigger: 'item',
            formatter: '{a} <br/>{b}: {c} ({d}%)'
          },
          legend: {
            orient: 'horizontal',
            bottom: 10,
            data: ['正面', '中性', '负面']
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
                { value: 0, name: '正面', itemStyle: { color: '#67C23A' } },
                { value: 0, name: '中性', itemStyle: { color: '#E6A23C' } },
                { value: 0, name: '负面', itemStyle: { color: '#F56C6C' } }
              ]
            }
          ]
        };
        
        distributionChart.setOption(option);
        
        // 添加错误处理
        distributionChart.on('error', (error) => {
          console.error('分布图渲染错误:', error);
          chartError.value = true;
        });
        
        return true;
      } catch (error) {
        console.error('初始化分布图失败:', error);
        chartError.value = true;
        return false;
      }
    };
    
    // 方法：更新趋势图数据
    const updateTrendChart = () => {
      try {
        if (!trendChart || !trendData.value.length) return;
        
        const dates = trendData.value.map(item => item.date);
        const positiveData = trendData.value.map(item => item.positive || 0);
        const neutralData = trendData.value.map(item => item.neutral || 0);
        const negativeData = trendData.value.map(item => item.negative || 0);
        
        trendChart.setOption({
          xAxis: {
            data: dates
          },
          series: [
            {
              name: '正面',
              data: positiveData
            },
            {
              name: '中性',
              data: neutralData
            },
            {
              name: '负面',
              data: negativeData
            }
          ]
        });
      } catch (error) {
        console.error('更新趋势图失败:', error);
        chartError.value = true;
      }
    };
    
    // 方法：更新分布图数据
    const updateDistributionChart = () => {
      try {
        if (!distributionChart) return;
        
        distributionChart.setOption({
          series: [
            {
              data: [
                { value: stats.value.positive || 0, name: '正面', itemStyle: { color: '#67C23A' } },
                { value: stats.value.neutral || 0, name: '中性', itemStyle: { color: '#E6A23C' } },
                { value: stats.value.negative || 0, name: '负面', itemStyle: { color: '#F56C6C' } }
              ]
            }
          ]
        });
      } catch (error) {
        console.error('更新分布图失败:', error);
        chartError.value = true;
      }
    };
    
    // 方法：获取电影列表
    const fetchMovies = async () => {
      if (!props.showMovieFilter) return;
      
      moviesLoading.value = true;
      try {
        const result = await apiCall('/api/movies');
        movies.value = result.movies || [];
      } catch (error) {
        console.error('获取电影列表失败:', error);
        ElMessage.error('获取电影列表失败，请检查网络连接');
        movies.value = [];
      } finally {
        moviesLoading.value = false;
      }
    };
    
    // 方法：获取情感趋势数据
    const fetchTrendData = async () => {
      try {
        const params = new URLSearchParams({
          days: selectedPeriod.value.toString()
        });
        
        if (selectedMovie.value) {
          params.append('movie_id', selectedMovie.value.toString());
        } else if (props.movieId) {
          params.append('movie_id', props.movieId.toString());
        }
        
        const result = await apiCall(`/api/sentiment/trend?${params}`);
        trendData.value = result.trend || [];
        
        // 确保图表已初始化后再更新数据
        if (chartInitialized.value) {
          await nextTick();
          updateTrendChart();
        }
      } catch (error) {
        console.error('获取情感趋势数据失败:', error);
        ElMessage.error('获取情感趋势数据失败，请检查网络连接');
        trendData.value = [];
        chartError.value = true;
      }
    };
    
    // 方法：获取情感统计数据
    const fetchStats = async () => {
      try {
        const movieId = selectedMovie.value || props.movieId;
        let url = '/api/movies';
        
        if (movieId) {
          url = `/api/movies/${movieId}`;
          const result = await apiCall(url);
          stats.value = result.movie?.sentiment_stats || { positive: 0, neutral: 0, negative: 0, total: 0 };
        } else {
          const result = await apiCall(url);
          const allStats = { positive: 0, neutral: 0, negative: 0, total: 0 };
          
          result.movies?.forEach(movie => {
            const movieStats = movie.sentiment_stats || {};
            allStats.positive += movieStats.positive || 0;
            allStats.neutral += movieStats.neutral || 0;
            allStats.negative += movieStats.negative || 0;
            allStats.total += movieStats.total || 0;
          });
          
          stats.value = allStats;
        }
        
        // 确保图表已初始化后再更新数据
        if (chartInitialized.value) {
          await nextTick();
          updateDistributionChart();
        }
      } catch (error) {
        console.error('获取情感统计数据失败:', error);
        ElMessage.error('获取情感统计数据失败，请检查网络连接');
        stats.value = { positive: 0, neutral: 0, negative: 0, total: 0 };
        chartError.value = true;
      }
    };
    
    // 方法：检查网络连接
    const checkNetworkConnection = () => {
      if (!navigator.onLine) {
        ElMessage.error('网络连接已断开，请检查网络设置');
        chartError.value = true;
        return false;
      }
      return true;
    };
    
    // 方法：刷新所有数据
    const refreshData = async () => {
      if (loading.value) return;
      
      // 检查网络连接
      if (!checkNetworkConnection()) return;
      
      loading.value = true;
      chartError.value = false;
      
      try {
        await Promise.all([
          fetchTrendData(),
          fetchStats()
        ]);
      } catch (error) {
        console.error('刷新数据失败:', error);
        ElMessage.error('刷新数据失败，请检查网络连接后重试');
        chartError.value = true;
      } finally {
        loading.value = false;
      }
    };
    
    // 方法：重试加载图表
    const retryLoadChart = async () => {
      // 检查网络连接
      if (!checkNetworkConnection()) return;
      
      chartError.value = false;
      chartInitialized.value = false;
      loading.value = true;
      
      try {
        await nextTick();
        
        // 延迟一点时间确保DOM已更新
        await new Promise(resolve => setTimeout(resolve, 200));
        
        const trendSuccess = await initTrendChart();
        const distributionSuccess = await initDistributionChart();
        
        if (trendSuccess && distributionSuccess) {
          chartInitialized.value = true;
          await refreshData();
        } else {
          chartError.value = true;
          ElMessage.error('图表初始化失败，请检查网络连接');
        }
      } catch (error) {
        console.error('重试加载图表失败:', error);
        chartError.value = true;
        ElMessage.error('图表加载失败，请检查网络连接后重试');
      } finally {
        loading.value = false;
      }
    };
    
    // 方法：处理电影选择变化
    const handleMovieChange = () => {
      refreshData();
    };
    
    // 方法：处理时间段选择变化
    const handlePeriodChange = () => {
      fetchTrendData();
    };
    
    // 方法：处理窗口大小变化
    const handleResize = () => {
      try {
        if (trendChart) {
          trendChart.resize();
        }
        if (distributionChart) {
          distributionChart.resize();
        }
      } catch (error) {
        console.error('图表大小调整失败:', error);
      }
    };
    
    // 监听网络状态变化
    const handleNetworkChange = () => {
      if (navigator.onLine) {
        // 网络恢复时，如果之前有错误，尝试重新加载
        if (chartError.value) {
          ElMessage.success('网络已连接，正在重新加载数据');
          retryLoadChart();
        }
      } else {
        ElMessage.error('网络连接已断开，图表可能无法正常显示');
        chartError.value = true;
      }
    };
    
    // 监听 props 变化
    watch(() => props.movieId, (newVal) => {
      if (newVal !== selectedMovie.value) {
        selectedMovie.value = newVal;
        refreshData();
      }
    });
    
    // 组件挂载时
    onMounted(async () => {
      try {
        // 检查网络连接
        if (!checkNetworkConnection()) {
          chartError.value = true;
          return;
        }
        
        // 添加网络状态监听
        window.addEventListener('online', handleNetworkChange);
        window.addEventListener('offline', handleNetworkChange);
        
        // 等待DOM渲染完成
        await nextTick();
        
        // 延迟一点时间确保DOM已完全渲染
        await new Promise(resolve => setTimeout(resolve, 200));
        
        // 初始化图表
        const trendSuccess = await initTrendChart();
        const distributionSuccess = await initDistributionChart();
        
        if (!trendSuccess || !distributionSuccess) {
          chartError.value = true;
          ElMessage.error('图表初始化失败，请检查网络连接');
          return;
        }
        
        chartInitialized.value = true;
        
        // 设置窗口大小变化监听
        window.addEventListener('resize', handleResize);
        
        // 使用ResizeObserver监听容器大小变化
        if (window.ResizeObserver) {
          resizeObserver = new ResizeObserver(handleResize);
          const chartContainer = document.querySelector('.charts-wrapper');
          if (chartContainer) {
            resizeObserver.observe(chartContainer);
          }
        }
        
        // 获取电影列表
        await fetchMovies();
        
        // 获取数据
        await refreshData();
      } catch (error) {
        console.error('组件初始化失败:', error);
        chartError.value = true;
        ElMessage.error('组件初始化失败，请检查网络连接后刷新页面');
      }
    });
    
    // 组件卸载时
    onUnmounted(() => {
      try {
        // 移除事件监听
        window.removeEventListener('resize', handleResize);
        window.removeEventListener('online', handleNetworkChange);
        window.removeEventListener('offline', handleNetworkChange);
        
        // 停止ResizeObserver
        if (resizeObserver) {
          resizeObserver.disconnect();
        }
        
        // 销毁图表实例
        safeDisposeChart(trendChart);
        safeDisposeChart(distributionChart);
      } catch (error) {
        console.error('组件清理失败:', error);
      }
    });
    
    return {
      loading,
      moviesLoading,
      chartError,
      trendData,
      stats,
      movies,
      selectedMovie,
      selectedPeriod,
      hasDistributionData,
      chartInitialized,
      trendChartRef,
      distributionChartRef,
      refreshData,
      retryLoadChart,
      handleMovieChange,
      handlePeriodChange
    };
  }
};
</script>

<style scoped>
.sentiment-chart-container {
  padding: 15px;
}

.chart-header {
  margin-bottom: 20px;
}

.chart-controls {
  display: flex;
  align-items: center;
}

.chart-card {
  height: 100%;
  transition: all 0.3s ease;
  border-radius: 10px;
  overflow: hidden;
}

.chart-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 15px rgba(0, 0, 0, 0.1);
}

.chart-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 500;
}

.chart-container {
  position: relative;
  height: 350px;
  padding: 20px;
  min-height: 350px;
}

.chart {
  width: 100%;
  height: 100%;
  min-height: 310px;
  min-width: 200px;
}

.no-data, .error-state {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  color: #909399;
}

.error-state {
  color: #f56c6c;
}

.stats-cards {
  margin-top: 20px;
}

.stat-card {
  height: 120px;
  border-radius: 10px;
  transition: all 0.3s ease;
  overflow: hidden;
}

.stat-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 15px rgba(0, 0, 0, 0.1);
}

.stat-content {
  display: flex;
  align-items: center;
  height: 100%;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  display: flex;
  justify-content: center;
  align-items: center;
  font-size: 24px;
  margin-right: 15px;
}

.positive-card .stat-icon {
  background-color: rgba(103, 194, 58, 0.1);
  color: #67C23A;
}

.neutral-card .stat-icon {
  background-color: rgba(230, 162, 60, 0.1);
  color: #E6A23C;
}

.negative-card .stat-icon {
  background-color: rgba(245, 108, 108, 0.1);
  color: #F56C6C;
}

.stat-info {
  display: flex;
  flex-direction: column;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 5px;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #303133;
}

.stat-percentage {
  font-size: 14px;
  color: #606266;
  margin-top: 5px;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .chart-controls {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }
  
  .chart-container {
    height: 300px;
  }
  
  .stat-card {
    margin-bottom: 15px;
  }
}
</style>