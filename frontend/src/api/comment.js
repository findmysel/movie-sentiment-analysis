import axios from 'axios';

/**
 * 评论相关API封装
 */
const commentApi = {
  /**
   * 获取评论列表
   * @param {Object} params - 查询参数
   * @param {Number} params.movie_id - 电影ID（可选）
   * @returns {Promise} - 返回评论列表
   */
  getComments(params = {}) {
    return axios.get('/api/comments', { params })
      .then(response => {
        if (response.data.success) {
          return response.data.comments;
        } else {
          throw new Error(response.data.message || '获取评论失败');
        }
      });
  },

  /**
   * 提交评论
   * @param {Object} data - 评论数据
   * @param {Number} data.movie_id - 电影ID
   * @param {String} data.content - 评论内容
   * @returns {Promise} - 返回提交结果
   */
  postComment(data) {
    return axios.post('/api/comments', data)
      .then(response => {
        if (response.data.success) {
          return response.data.comment;
        } else {
          throw new Error(response.data.message || '提交评论失败');
        }
      });
  },

  /**
   * 删除评论（仅管理员）
   * @param {Number} commentId - 评论ID
   * @returns {Promise} - 返回删除结果
   */
  deleteComment(commentId) {
    return axios.delete(`/api/comments/${commentId}`)
      .then(response => {
        if (response.data.success) {
          return response.data;
        } else {
          throw new Error(response.data.message || '删除评论失败');
        }
      });
  },

  /**
   * 获取情感趋势数据
   * @param {Object} params - 查询参数
   * @param {Number} params.days - 天数（默认7天）
   * @param {Number} params.movie_id - 电影ID（可选）
   * @returns {Promise} - 返回情感趋势数据
   */
  getSentimentTrend(params = { days: 7 }) {
    return axios.get('/api/sentiment/trend', { params })
      .then(response => {
        if (response.data.success) {
          return {
            trend: response.data.trend,
            period: response.data.period
          };
        } else {
          throw new Error(response.data.message || '获取情感趋势失败');
        }
      });
  },

  /**
   * 分析评论情感
   * @param {String} text - 评论文本
   * @returns {Promise} - 返回情感分析结果
   */
  analyzeComment(text) {
    return axios.post('/api/analyze', { text })
      .then(response => {
        if (response.data.success) {
          return {
            sentiment: response.data.sentiment,
            text: response.data.text
          };
        } else {
          throw new Error(response.data.message || '情感分析失败');
        }
      });
  }
};

export default commentApi;