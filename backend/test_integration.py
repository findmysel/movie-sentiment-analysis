"""
系统集成测试
Final Checkpoint - 验证所有功能正常工作

测试覆盖:
- 用户注册/登录
- 情感分析（单条和批量）
- 评论提交和获取
- 权限控制
- 数据导出
- 文本清洗和去重
"""

import pytest
import json
import sys
import os

# 添加backend目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, get_db_connection
from sentiment_analyzer import BertSentimentAnalyzer, RuleBasedAnalyzer, get_sentiment_analyzer
from data_processing import clean_text, compute_content_hash, deduplicate_comments, is_duplicate_comment


def db_available():
    """检查数据库是否可用"""
    try:
        conn = get_db_connection()
        if conn:
            conn.close()
            return True
        return False
    except:
        return False


# 数据库可用性标记
requires_db = pytest.mark.skipif(not db_available(), reason="需要MySQL数据库连接")


class TestSentimentAnalyzer:
    """情感分析模块测试"""
    
    def test_rule_based_analyzer_positive(self):
        """测试规则分析器 - 正面情感"""
        analyzer = RuleBasedAnalyzer()
        result = analyzer.analyze("这部电影太棒了，非常好看，强烈推荐！")
        assert result['sentiment'] == 'positive'
        assert 0 <= result['confidence'] <= 1
    
    def test_rule_based_analyzer_negative(self):
        """测试规则分析器 - 负面情感"""
        analyzer = RuleBasedAnalyzer()
        result = analyzer.analyze("这部电影太烂了，浪费时间，非常失望")
        assert result['sentiment'] == 'negative'
        assert 0 <= result['confidence'] <= 1
    
    def test_rule_based_analyzer_neutral(self):
        """测试规则分析器 - 中性情感"""
        analyzer = RuleBasedAnalyzer()
        result = analyzer.analyze("今天看了一部电影")
        assert result['sentiment'] == 'neutral'
        assert 0 <= result['confidence'] <= 1
    
    def test_rule_based_analyzer_empty_text(self):
        """测试规则分析器 - 空文本"""
        analyzer = RuleBasedAnalyzer()
        result = analyzer.analyze("")
        assert result['sentiment'] == 'neutral'
        assert result['confidence'] == 0.5
    
    def test_sentiment_analyzer_result_completeness(self):
        """Property 1: 情感分析结果完整性 - 验证返回结果包含必要字段"""
        analyzer = get_sentiment_analyzer()
        result = analyzer.analyze("这是一个测试文本")
        
        # 验证必要字段存在
        assert 'sentiment' in result
        assert 'confidence' in result
        
        # 验证sentiment值有效
        assert result['sentiment'] in ['positive', 'neutral', 'negative']
        
        # 验证confidence在0-1之间
        assert 0 <= result['confidence'] <= 1
    
    def test_batch_analysis_count_consistency(self):
        """Property 2: 批量分析结果数量一致性"""
        analyzer = get_sentiment_analyzer()
        texts = [
            "这部电影很好看",
            "剧情太无聊了",
            "演员演技一般",
            "特效非常震撼",
            "不推荐观看"
        ]
        
        results = analyzer.analyze_batch(texts)
        
        # 验证结果数量与输入数量一致
        assert len(results) == len(texts)
        
        # 验证每个结果都符合Property 1的要求
        for result in results:
            assert 'sentiment' in result
            assert 'confidence' in result
            assert result['sentiment'] in ['positive', 'neutral', 'negative']
            assert 0 <= result['confidence'] <= 1


class TestDataProcessing:
    """数据处理模块测试"""
    
    def test_clean_text_html_tags(self):
        """Property 3: 文本清洗有效性 - HTML标签去除"""
        text = "<p>这是一段<b>测试</b>文本</p>"
        cleaned = clean_text(text)
        assert '<' not in cleaned
        assert '>' not in cleaned
        assert '测试' in cleaned
    
    def test_clean_text_whitespace(self):
        """Property 3: 文本清洗有效性 - 首尾空白去除"""
        text = "   这是测试文本   "
        cleaned = clean_text(text)
        assert not cleaned.startswith(' ')
        assert not cleaned.endswith(' ')
    
    def test_clean_text_multiple_spaces(self):
        """Property 3: 文本清洗有效性 - 多余空白处理"""
        text = "这是    测试    文本"
        cleaned = clean_text(text)
        assert '    ' not in cleaned
    
    def test_clean_text_html_entities(self):
        """Property 3: 文本清洗有效性 - HTML实体解码"""
        text = "测试&amp;文本&lt;标签&gt;"
        cleaned = clean_text(text)
        assert '&amp;' not in cleaned
        assert '&lt;' not in cleaned
        assert '&gt;' not in cleaned
    
    def test_deduplicate_comments_idempotent(self):
        """Property 4: 评论去重幂等性"""
        comments = [
            {'content': '这部电影很好看'},
            {'content': '这部电影很好看'},  # 重复
            {'content': '剧情不错'},
            {'content': '这部电影很好看'},  # 重复
        ]
        
        # 第一次去重
        result1 = deduplicate_comments(comments)
        # 第二次去重
        result2 = deduplicate_comments(result1)
        
        # 验证去重后没有重复内容
        contents = [c['content'] for c in result1]
        assert len(contents) == len(set(contents))
        
        # 验证幂等性：多次去重结果相同
        assert len(result1) == len(result2)
    
    def test_is_duplicate_comment(self):
        """测试重复评论检测"""
        existing_hashes = {compute_content_hash("这是已有评论")}
        
        # 相同内容应该被检测为重复
        assert is_duplicate_comment("这是已有评论", existing_hashes)
        
        # 不同内容不应该被检测为重复
        assert not is_duplicate_comment("这是新评论", existing_hashes)
    
    def test_compute_content_hash_consistency(self):
        """测试哈希计算一致性"""
        text = "测试文本内容"
        hash1 = compute_content_hash(text)
        hash2 = compute_content_hash(text)
        
        # 相同内容应该产生相同哈希
        assert hash1 == hash2
        
        # 不同内容应该产生不同哈希
        hash3 = compute_content_hash("不同的文本")
        assert hash1 != hash3


class TestAPIEndpoints:
    """API接口测试"""
    
    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app.config['TESTING'] = True
        with app.test_client() as client:
            yield client
    
    def test_analyze_endpoint(self, client):
        """测试单条情感分析接口"""
        response = client.post('/api/analyze',
            data=json.dumps({'text': '这部电影非常精彩'}),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] == True
        assert 'sentiment' in data
        assert 'confidence' in data
        assert data['sentiment'] in ['positive', 'neutral', 'negative']
    
    def test_analyze_endpoint_empty_text(self, client):
        """测试空文本情感分析"""
        response = client.post('/api/analyze',
            data=json.dumps({'text': ''}),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] == False
    
    def test_batch_analyze_endpoint(self, client):
        """测试批量情感分析接口"""
        texts = ['好看', '难看', '一般']
        response = client.post('/api/analyze/batch',
            data=json.dumps({'texts': texts}),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] == True
        assert len(data['results']) == len(texts)
        assert data['total'] == len(texts)
    
    def test_batch_analyze_empty_list(self, client):
        """测试空列表批量分析"""
        response = client.post('/api/analyze/batch',
            data=json.dumps({'texts': []}),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] == False
    
    @requires_db
    def test_movies_endpoint(self, client):
        """测试获取电影列表接口"""
        response = client.get('/api/movies')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] == True
        assert 'movies' in data
    
    def test_model_status_endpoint(self, client):
        """测试获取模型状态接口"""
        response = client.get('/api/model/status')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] == True
        assert 'status' in data
    
    def test_crawl_status_endpoint(self, client):
        """测试获取爬虫状态接口"""
        response = client.get('/api/crawl/status')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] == True
        assert 'status' in data
    
    @requires_db
    def test_comments_get_endpoint(self, client):
        """测试获取评论列表接口"""
        response = client.get('/api/comments')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] == True
        assert 'comments' in data
        assert 'pagination' in data


class TestAuthenticationAndAuthorization:
    """认证和授权测试"""
    
    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app.config['TESTING'] = True
        with app.test_client() as client:
            yield client
    
    def test_comment_without_auth(self, client):
        """Property 10: 未认证用户评论限制"""
        response = client.post('/api/comments',
            data=json.dumps({
                'movie_id': 1,
                'content': '这是一条测试评论内容'
            }),
            content_type='application/json'
        )
        
        # 未认证应该返回401
        assert response.status_code == 401
    
    def test_admin_endpoint_without_auth(self, client):
        """Property 11: 管理员权限控制 - 未认证访问"""
        response = client.get('/api/users')
        
        # 未认证应该返回401
        assert response.status_code == 401
    
    def test_export_comments_without_auth(self, client):
        """测试未认证导出评论"""
        response = client.get('/api/export/comments')
        
        # 未认证应该返回401
        assert response.status_code == 401
    
    def test_export_statistics_without_auth(self, client):
        """测试未认证导出统计"""
        response = client.get('/api/export/statistics')
        
        # 未认证应该返回401
        assert response.status_code == 401
    
    def test_crawl_start_without_auth(self, client):
        """测试未认证启动爬虫"""
        response = client.post('/api/crawl/start',
            data=json.dumps({}),
            content_type='application/json'
        )
        
        # 未认证应该返回401
        assert response.status_code == 401


class TestUserRegistrationValidation:
    """用户注册验证测试"""
    
    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app.config['TESTING'] = True
        with app.test_client() as client:
            yield client
    
    def test_username_too_short(self, client):
        """Property 7: 用户名验证规则 - 过短"""
        response = client.post('/api/register',
            data=json.dumps({
                'username': 'ab',  # 少于3字符
                'password': '123456'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] == False
    
    def test_username_too_long(self, client):
        """Property 7: 用户名验证规则 - 过长"""
        response = client.post('/api/register',
            data=json.dumps({
                'username': 'a' * 21,  # 超过20字符
                'password': '123456'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] == False
    
    def test_password_too_short(self, client):
        """Property 8: 密码强度验证规则 - 过短"""
        response = client.post('/api/register',
            data=json.dumps({
                'username': 'testuser',
                'password': '12345'  # 少于6字符
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] == False


class TestSentimentTrend:
    """情感趋势测试"""
    
    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        app.config['TESTING'] = True
        with app.test_client() as client:
            yield client
    
    @requires_db
    def test_sentiment_trend_default(self, client):
        """测试默认情感趋势"""
        response = client.get('/api/sentiment/trend')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] == True
        assert 'trend' in data
        assert 'overall_stats' in data
    
    @requires_db
    def test_sentiment_trend_with_days(self, client):
        """测试指定天数的情感趋势"""
        response = client.get('/api/sentiment/trend?days=30')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] == True
    
    @requires_db
    def test_sentiment_trend_with_movie_filter(self, client):
        """测试按电影筛选的情感趋势"""
        response = client.get('/api/sentiment/trend?movie_id=1')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] == True


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
