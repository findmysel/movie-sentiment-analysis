import axios from 'axios';
import { ElMessage } from 'element-plus';

// 创建axios实例
const recommendApi = axios.create({
  timeout: 10000, // 请求超时时间
  headers: {
    'Content-Type': 'application/json'
  }
});

// 请求拦截器
recommendApi.interceptors.request.use(
  config => {
    // 从localStorage获取token
    const token = localStorage.getItem('token');
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
  },
  error => {
    console.error('请求错误:', error);
    return Promise.reject(error);
  }
);

// 响应拦截器
recommendApi.interceptors.response.use(
  response => {
    return response.data;
  },
  error => {
    // 处理错误响应
    let message = '未知错误';
    if (error.response) {
      // 服务器返回错误
      const { status, data } = error.response;
      
      switch (status) {
        case 401:
          message = '未授权，请重新登录';
          // 可以在这里处理登出逻辑
          break;
        case 403:
          message = '拒绝访问';
          break;
        case 404:
          message = '请求的资源不存在';
          break;
        case 500:
          message = '服务器错误';
          break;
        default:
          message = data.message || `请求失败(${status})`;
      }
    } else if (error.request) {
      // 请求发出但没有收到响应
      message = '服务器无响应，请检查网络';
    } else {
      // 请求配置出错
      message = error.message;
    }
    
    // 显示错误消息
    ElMessage.error(message);
    
    return Promise.reject(error);
  }
);

// 获取个性化推荐
const getRecommendations = (limit = 10) => {
  return recommendApi.get(`/api/recommend?limit=${limit}`);
};

// 获取相似电影推荐
const getSimilarMovies = (movieId, limit = 5) => {
  return recommendApi.get(`/api/recommend/similar/${movieId}?limit=${limit}`);
};

// 获取热门推荐
const getPopularRecommendations = (limit = 10) => {
  return recommendApi.get(`/api/recommend/popular?limit=${limit}`);
};

// 获取基于用户历史的推荐
const getUserHistoryRecommendations = (limit = 10) => {
  return recommendApi.get(`/api/recommend/history?limit=${limit}`);
};

// 刷新推荐缓存
const refreshRecommendations = () => {
  return recommendApi.post('/api/recommend/refresh');
};

// 获取推荐统计数据
const getRecommendationStats = () => {
  return recommendApi.get('/api/recommend/stats');
};

export default {
  getRecommendations,
  getSimilarMovies,
  getPopularRecommendations,
  getUserHistoryRecommendations,
  refreshRecommendations,
  getRecommendationStats
};