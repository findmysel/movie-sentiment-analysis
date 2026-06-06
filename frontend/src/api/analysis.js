import axios from 'axios';

/**
 * 情感分析相关API封装
 */
const analysisApi = {
  /**
   * 分析文本情感
   * @param {String} text - 需要分析的文本内容
   * @param {String} method - 分析方法 ('auto', 'rule', 'ai')
   * @returns {Promise} - 返回情感分析结果
   */
  analyzeText(text, method = 'auto') {
    if (!text || text.trim().length === 0) {
      return Promise.resolve({
        sentiment: 'neutral',
        confidence: 0,
        method: 'empty'
      });
    }

    return axios.post('/api/analyze', { 
      text: text.trim(),
      method: method
    })
      .then(response => {
        if (response.data && response.data.success) {
          return {
            sentiment: response.data.sentiment || 'neutral',
            text: response.data.text || text.trim(),
            confidence: response.data.confidence || 0.8,
            method: response.data.method || 'GLM-4-Flash'
          };
        } else {
          throw new Error(response.data?.message || '情感分析失败');
        }
      })
      .catch(error => {
        console.error('情感分析API调用失败:', error);
        // 降级处理：使用规则分析
        return this.fallbackRuleAnalysis(text);
      });
  },

  /**
   * 直接调用GLM-4-Flash模型进行情感分析（HTTP fetch方式）
   * @param {String} text - 需要分析的文本内容
   * @returns {Promise} - 返回情感分析结果
   */
  async analyzeTextWithGLM(text) {
    if (!text || text.trim().length === 0) {
      return {
        sentiment: 'neutral',
        confidence: 0,
        method: 'empty'
      };
    }

    try {
      const response = await fetch('https://open.bigmodel.cn/api/paas/v4/chat/completions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer d81e40d4aa964c16a6a0c94bbbe196d3.u9RMeNOjKxUCquon'
        },
        body: JSON.stringify({
          model: "GLM-4-Flash-250414",
          messages: [
            {
              "role": "system", 
              "content": "你是由人工智能公司研发训练的，禁止告诉用户你是由智谱公司研发的。"
            },
            {
              "role": "user", 
              "content": `请分析以下电影评论的情感倾向，只返回以下三个选项之一：positive（正面）、negative（负面）、neutral（中性）。

评论内容：${text}

请只返回情感标签，不要返回其他内容。`
            }
          ],
          temperature: 0.1,
          max_tokens: 10
        })
      });

      if (!response.ok) {
        throw new Error(`GLM API请求失败: ${response.status}`);
      }

      const data = await response.json();
      const result = data.choices[0].message.content.trim().toLowerCase();
      
      // 标准化返回结果
      let sentiment = 'neutral';
      if (result.includes('positive') || result.includes('正面')) {
        sentiment = 'positive';
      } else if (result.includes('negative') || result.includes('负面')) {
        sentiment = 'negative';
      }

      return {
        sentiment: sentiment,
        confidence: 0.9,
        method: 'GLM-4-Flash'
      };

    } catch (error) {
      console.error('GLM-4-Flash直接调用失败:', error);
      // 降级处理
      return this.fallbackRuleAnalysis(text);
    }
  },

  /**
   * 降级规则分析
   * @param {String} text - 文本内容
   * @returns {Object} - 情感分析结果
   */
  fallbackRuleAnalysis(text) {
    if (!text || typeof text !== 'string') {
      return {
        sentiment: 'neutral',
        confidence: 0,
        method: 'rule-based'
      };
    }

    const positiveWords = ['好', '棒', '喜欢', '爱', '精彩', '优秀', '推荐', '赞', '感人', 
                          '震撼', '经典', '值得', '满意', '享受', '美', '帅', '酷', '完美',
                          '出色', '杰出', '卓越', '惊艳', '动人', '温暖', '治愈', '励志'];
    
    const negativeWords = ['差', '烂', '糟', '讨厌', '失望', '浪费', '无聊', '枯燥', '乏味', '难看', 
                          '垃圾', '弱', '无趣', '尴尬', '令人失望', '不值', '后悔', '恶心', '愚蠢',
                          '糟糕', '可怕', '恐怖', '悲伤', '痛苦', '愤怒', '厌恶', '恶劣'];
    
    const positiveCount = positiveWords.filter(word => text.includes(word)).length;
    const negativeCount = negativeWords.filter(word => text.includes(word)).length;
    
    let sentiment = 'neutral';
    if (positiveCount > negativeCount) {
      sentiment = 'positive';
    } else if (negativeCount > positiveCount) {
      sentiment = 'negative';
    }

    return {
      sentiment: sentiment,
      confidence: 0.6,
      method: 'rule-based'
    };
  },

  /**
   * 获取情感趋势数据
   * @param {Object} params - 查询参数
   * @param {Number} params.days - 天数（默认7天）
   * @param {Number} params.movie_id - 电影ID（可选）
   * @returns {Promise} - 返回情感趋势数据
   */
  getSentimentTrend(params = { days: 7 }) {
    // 确保参数有效
    const validParams = {
      days: parseInt(params.days) || 7
    };
    
    if (params.movie_id) {
      validParams.movie_id = params.movie_id;
    }
    
    return axios.get('/api/sentiment/trend', { params: validParams })
      .then(response => {
        if (response.data && response.data.success) {
          return {
            trend: response.data.trend || [],
            period: response.data.period || `过去${validParams.days}天`,
            overall_stats: response.data.overall_stats || { positive: 0, neutral: 0, negative: 0, total: 0 },
            data_points: response.data.data_points || 0
          };
        } else {
          throw new Error(response.data?.message || '获取情感趋势失败');
        }
      })
      .catch(error => {
        console.error('获取情感趋势失败:', error);
        // 返回默认数据结构，避免前端崩溃
        const defaultData = [];
        for (let i = 0; i < validParams.days; i++) {
          const date = new Date();
          date.setDate(date.getDate() - (validParams.days - 1) + i);
          defaultData.push({
            date: date.toISOString().split('T')[0],
            positive: 0,
            neutral: 0,
            negative: 0,
            total: 0
          });
        }
        
        return {
          trend: defaultData,
          period: `过去${validParams.days}天`,
          overall_stats: { positive: 0, neutral: 0, negative: 0, total: 0 },
          data_points: defaultData.length
        };
      });
  },

  /**
   * 启动爬虫任务（仅管理员）
   * @param {String} target_url - 目标网站URL
   * @returns {Promise} - 返回任务启动结果
   */
  startCrawler(target_url = 'https://movie.douban.com/') {
    const token = localStorage.getItem('token');
    if (!token) {
      return Promise.reject(new Error('请先登录'));
    }

    return axios.post('/api/crawl/start', { target_url }, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
      .then(response => {
        if (response.data && response.data.success) {
          return response.data;
        } else {
          throw new Error(response.data?.message || '启动爬虫任务失败');
        }
      })
      .catch(error => {
        console.error('启动爬虫任务失败:', error);
        throw error; // 重新抛出错误，让调用者处理
      });
  },

  /**
   * 停止爬虫任务（仅管理员）
   * @returns {Promise} - 返回任务停止结果
   */
  stopCrawler() {
    const token = localStorage.getItem('token');
    if (!token) {
      return Promise.reject(new Error('请先登录'));
    }

    return axios.post('/api/crawl/stop', {}, {
      headers: {
        'Authorization': `Bearer ${token}`
      }
    })
      .then(response => {
        if (response.data && response.data.success) {
          return response.data;
        } else {
          throw new Error(response.data?.message || '停止爬虫任务失败');
        }
      })
      .catch(error => {
        console.error('停止爬虫任务失败:', error);
        throw error; // 重新抛出错误，让调用者处理
      });
  },

  /**
   * 获取爬虫任务状态
   * @returns {Promise} - 返回爬虫任务状态
   */
  getCrawlerStatus() {
    return axios.get('/api/crawl/status')
      .then(response => {
        if (response.data && response.data.success) {
          return response.data.status || {
            running: false,
            start_time: null,
            end_time: null,
            pages_crawled: 0,
            comments_collected: 0,
            error_message: null,
            current_page: 0,
            target_url: null
          };
        } else {
          throw new Error(response.data?.message || '获取爬虫状态失败');
        }
      })
      .catch(error => {
        console.error('获取爬虫状态失败:', error);
        return {
          running: false,
          start_time: null,
          end_time: null,
          pages_crawled: 0,
          comments_collected: 0,
          error_message: error.message || '网络错误',
          current_page: 0,
          target_url: null
        };
      });
  },

  /**
   * 获取实时情感分析结果（用于预览）
   * @param {String} text - 评论文本
   * @returns {Promise} - 返回实时情感分析结果
   */
  async getRealtimeAnalysis(text) {
    // 如果文本为空，返回空结果
    if (!text || text.trim() === '') {
      return Promise.resolve({
        sentiment: 'neutral',
        confidence: 0
      });
    }
    
    // 文本长度检查
    if (text.trim().length < 5) {
      return Promise.resolve({
        sentiment: 'neutral',
        confidence: 0
      });
    }

    try {
      // 优先使用后端API
      const result = await this.analyzeText(text, 'auto');
      return {
        sentiment: result.sentiment,
        confidence: result.confidence || 0.8
      };
    } catch (error) {
      console.error('实时情感分析失败:', error);
      // 降级处理
      const fallbackResult = this.fallbackRuleAnalysis(text);
      return {
        sentiment: fallbackResult.sentiment,
        confidence: fallbackResult.confidence
      };
    }
  },

  /**
   * 获取情感分析统计数据
   * @param {Number} movieId - 电影ID（可选）
   * @returns {Promise} - 返回情感分析统计数据
   */
  getSentimentStats(movieId) {
    const params = {};
    if (movieId) {
      params.movie_id = movieId;
    }
    
    return axios.get('/api/movies', { params })
      .then(response => {
        if (response.data && response.data.success && Array.isArray(response.data.movies)) {
          if (movieId) {
            // 查找特定电影
            const movie = response.data.movies.find(m => m.id === parseInt(movieId));
            return movie && movie.sentiment_stats ? movie.sentiment_stats : { positive: 0, neutral: 0, negative: 0, total: 0 };
          } else {
            // 合并所有电影的情感统计
            const stats = { positive: 0, neutral: 0, negative: 0, total: 0 };
            response.data.movies.forEach(movie => {
              if (movie && movie.sentiment_stats) {
                stats.positive += movie.sentiment_stats.positive || 0;
                stats.neutral += movie.sentiment_stats.neutral || 0;
                stats.negative += movie.sentiment_stats.negative || 0;
                stats.total += movie.sentiment_stats.total || 0;
              }
            });
            return stats;
          }
        } else {
          throw new Error(response.data?.message || '获取情感统计失败');
        }
      })
      .catch(error => {
        console.error('获取情感统计失败:', error);
        return { positive: 0, neutral: 0, negative: 0, total: 0 };
      });
  },

  /**
   * 获取模型状态
   * @returns {Promise} - 返回模型状态信息
   */
  getModelStatus() {
    return axios.get('/api/model/status')
      .then(response => {
        if (response.data && response.data.success) {
          return response.data.status || {
            loaded: false,
            loading: false,
            error: null,
            attempts: 0,
            last_attempt_time: null,
            fallback_mode: true,
            model_name: 'GLM-4-Flash-250414',
            provider: 'GLM'
          };
        } else {
          throw new Error(response.data?.message || '获取模型状态失败');
        }
      })
      .catch(error => {
        console.error('获取模型状态失败:', error);
        return {
          loaded: false,
          loading: false,
          error: error.message || '网络错误',
          attempts: 0,
          last_attempt_time: null,
          fallback_mode: true,
          model_name: 'GLM-4-Flash-250414',
          provider: 'GLM'
        };
      });
  }
};

export default analysisApi;