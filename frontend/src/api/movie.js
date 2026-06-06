import axios from 'axios';

/**
 * 电影相关API封装
 */
const movieApi = {
  /**
   * 获取电影列表
   * @returns {Promise} - 返回电影列表
   */
  getMovies() {
    return axios.get('/api/movies')
      .then(response => {
        // 增强数据验证
        if (response.data && response.data.success === true && Array.isArray(response.data.movies)) {
          // 确保每部电影都有有效的数据结构
          const validatedMovies = response.data.movies.map(movie => ({
            id: movie.id || 0,
            title: movie.title || '未知电影',
            description: movie.description || '',
            poster_url: movie.poster_url || '/images/movie-placeholder.svg',
            release_date: movie.release_date || '',
            sentiment_stats: {
              positive: movie.sentiment_stats?.positive || 0,
              neutral: movie.sentiment_stats?.neutral || 0,
              negative: movie.sentiment_stats?.negative || 0,
              total: movie.sentiment_stats?.total || 0
            }
          }));
          return {
            success: true,
            movies: validatedMovies
          };
        } else {
          throw new Error(response.data?.message || '获取电影列表失败：数据格式错误');
        }
      })
      .catch(error => {
        console.error('获取电影列表错误:', error);
        throw new Error(error.response?.data?.message || error.message || '获取电影列表失败');
      });
  },

  /**
   * 获取电影详情
   * @param {Number} movieId - 电影ID
   * @returns {Promise} - 返回电影详情
   */
  getMovieDetail(movieId) {
    if (!movieId) {
      return Promise.reject(new Error('电影ID不能为空'));
    }
    
    return axios.get(`/api/movies/${movieId}`)
      .then(response => {
        if (response.data && response.data.success === true && response.data.movie) {
          // 确保电影详情数据结构完整
          const movie = response.data.movie;
          return {
            ...movie,
            poster_url: movie.poster_url || '/images/movie-placeholder.svg',
            sentiment_stats: movie.sentiment_stats || {
              positive: 0,
              neutral: 0,
              negative: 0,
              total: 0
            },
            comments: Array.isArray(movie.comments) ? movie.comments : []
          };
        } else {
          throw new Error(response.data?.message || '获取电影详情失败：数据格式错误');
        }
      })
      .catch(error => {
        console.error('获取电影详情错误:', error);
        throw new Error(error.response?.data?.message || error.message || '获取电影详情失败');
      });
  },

  /**
   * 获取电影情感统计数据
   * @param {Number} movieId - 电影ID（可选）
   * @returns {Promise} - 返回情感统计数据
   */
  getMovieSentimentStats(movieId) {
    const params = {};
    if (movieId) {
      params.movie_id = movieId;
    }
    
    return axios.get('/api/movies', { params })
      .then(response => {
        if (response.data && response.data.success === true) {
          if (movieId) {
            // 查找特定电影
            const movie = response.data.movies.find(m => m.id === parseInt(movieId));
            return movie?.sentiment_stats || { positive: 0, neutral: 0, negative: 0, total: 0 };
          } else {
            // 返回所有电影
            return response.data.movies;
          }
        } else {
          throw new Error(response.data?.message || '获取电影情感统计失败：数据格式错误');
        }
      })
      .catch(error => {
        console.error('获取电影情感统计错误:', error);
        throw new Error(error.response?.data?.message || error.message || '获取电影情感统计失败');
      });
  },

  /**
   * 获取电影评论
   * @param {Number} movieId - 电影ID
   * @returns {Promise} - 返回电影评论
   */
  getMovieComments(movieId) {
    if (!movieId) {
      return Promise.reject(new Error('电影ID不能为空'));
    }
    
    return axios.get('/api/comments', { params: { movie_id: movieId } })
      .then(response => {
        if (response.data && response.data.success === true && Array.isArray(response.data.comments)) {
          return response.data.comments;
        } else {
          throw new Error(response.data?.message || '获取电影评论失败：数据格式错误');
        }
      })
      .catch(error => {
        console.error('获取电影评论错误:', error);
        throw new Error(error.response?.data?.message || error.message || '获取电影评论失败');
      });
  },

  /**
   * 获取电影情感趋势
   * @param {Number} movieId - 电影ID
   * @param {Number} days - 天数（默认7天）
   * @returns {Promise} - 返回情感趋势数据
   */
  getMovieSentimentTrend(movieId, days = 7) {
    const params = { days };
    if (movieId) {
      params.movie_id = movieId;
    }
    
    return axios.get('/api/sentiment/trend', { params })
      .then(response => {
        if (response.data && response.data.success === true && Array.isArray(response.data.trend)) {
          return {
            trend: response.data.trend,
            period: response.data.period || `过去${days}天`,
            overall_stats: response.data.overall_stats || { 
              positive: 0, 
              neutral: 0, 
              negative: 0, 
              total: 0 
            }
          };
        } else {
          throw new Error(response.data?.message || '获取电影情感趋势失败：数据格式错误');
        }
      })
      .catch(error => {
        console.error('获取电影情感趋势错误:', error);
        throw new Error(error.response?.data?.message || error.message || '获取电影情感趋势失败');
      });
  },

  /**
   * 提交电影评论
   * @param {Object} data - 评论数据
   * @param {Number} data.movie_id - 电影ID
   * @param {String} data.content - 评论内容
   * @returns {Promise} - 返回提交结果
   */
  postMovieComment(data) {
    if (!data || !data.movie_id || !data.content) {
      return Promise.reject(new Error('评论数据不完整'));
    }
    
    return axios.post('/api/comments', data)
      .then(response => {
        if (response.data && response.data.success === true && response.data.comment) {
          return response.data.comment;
        } else {
          throw new Error(response.data?.message || '提交评论失败：数据格式错误');
        }
      })
      .catch(error => {
        console.error('提交评论错误:', error);
        throw new Error(error.response?.data?.message || error.message || '提交评论失败');
      });
  }
};

export default movieApi;