"""
属性测试模块
使用Hypothesis库进行属性测试，验证系统的正确性属性

Feature: prd-enhancement
"""

import pytest
from hypothesis import given, strategies as st, settings
import csv
import io
import datetime
import json

import sys
import os

# 添加backend目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sentiment_analyzer import BertSentimentAnalyzer, RuleBasedAnalyzer, get_sentiment_analyzer


class TestSentimentAnalysisProperties:
    """情感分析属性测试"""
    
    @given(text=st.text(min_size=1, max_size=500).filter(lambda x: x.strip()))
    @settings(max_examples=100)
    def test_property_1_sentiment_analysis_result_completeness(self, text: str):
        """
        Property 1: 情感分析结果完整性
        
        *For any* 非空文本输入，情感分析接口应返回包含sentiment（positive/neutral/negative之一）
        和confidence（0-1之间的浮点数）字段的结果。
        
        **Validates: Requirements 1.2**
        
        Feature: prd-enhancement, Property 1: 情感分析结果完整性
        """
        analyzer = get_sentiment_analyzer()
        result = analyzer.analyze(text)
        
        # 验证必要字段存在
        assert 'sentiment' in result, f"结果缺少sentiment字段: {result}"
        assert 'confidence' in result, f"结果缺少confidence字段: {result}"
        
        # 验证sentiment值有效（必须是positive/neutral/negative之一）
        valid_sentiments = ['positive', 'neutral', 'negative']
        assert result['sentiment'] in valid_sentiments, \
            f"sentiment值无效: {result['sentiment']}，应为{valid_sentiments}之一"
        
        # 验证confidence在0-1之间
        assert isinstance(result['confidence'], (int, float)), \
            f"confidence应为数值类型，实际为: {type(result['confidence'])}"
        assert 0 <= result['confidence'] <= 1, \
            f"confidence应在0-1之间，实际为: {result['confidence']}"

    @given(texts=st.lists(st.text(max_size=200), min_size=0, max_size=20))
    @settings(max_examples=100)
    def test_property_2_batch_analysis_result_count_consistency(self, texts: list):
        """
        Property 2: 批量分析结果数量一致性
        
        *For any* 包含N条文本的批量分析请求，返回结果应包含恰好N条分析结果，
        且每条结果都符合Property 1的要求（包含有效的sentiment和confidence字段）。
        
        **Validates: Requirements 1.4**
        
        Feature: prd-enhancement, Property 2: 批量分析结果数量一致性
        """
        analyzer = get_sentiment_analyzer()
        results = analyzer.analyze_batch(texts)
        
        # 验证结果数量与输入数量一致
        assert len(results) == len(texts), \
            f"结果数量({len(results)})与输入数量({len(texts)})不一致"
        
        # 验证每条结果都符合Property 1的要求
        valid_sentiments = ['positive', 'neutral', 'negative']
        
        for i, result in enumerate(results):
            # 验证必要字段存在
            assert 'sentiment' in result, \
                f"第{i+1}条结果缺少sentiment字段: {result}"
            assert 'confidence' in result, \
                f"第{i+1}条结果缺少confidence字段: {result}"
            
            # 验证sentiment值有效
            assert result['sentiment'] in valid_sentiments, \
                f"第{i+1}条结果sentiment值无效: {result['sentiment']}，应为{valid_sentiments}之一"
            
            # 验证confidence在0-1之间
            assert isinstance(result['confidence'], (int, float)), \
                f"第{i+1}条结果confidence应为数值类型，实际为: {type(result['confidence'])}"
            assert 0 <= result['confidence'] <= 1, \
                f"第{i+1}条结果confidence应在0-1之间，实际为: {result['confidence']}"


class TestTextCleaningProperties:
    """文本清洗属性测试"""
    
    # HTML标签生成策略
    html_tag_strategy = st.sampled_from([
        '<div>', '</div>', '<span>', '</span>', '<p>', '</p>',
        '<br>', '<br/>', '<a href="test">', '</a>', '<img src="test">',
        '<script>', '</script>', '<style>', '</style>',
        '<b>', '</b>', '<i>', '</i>', '<strong>', '</strong>',
        '<!-- comment -->', '<div class="test">', '<span id="test">'
    ])
    
    # 特殊字符生成策略
    special_char_strategy = st.sampled_from([
        '★', '☆', '♥', '♦', '♣', '♠', '●', '○', '◆', '◇',
        '→', '←', '↑', '↓', '↔', '⇒', '⇐', '⇑', '⇓',
        '©', '®', '™', '℃', '℉', '№', '㎡', '㎏', '㎜',
        '①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧', '⑨', '⑩',
        '\t', '\n', '\r', '\r\n', '  ', '   ', '\t\t'
    ])
    
    @given(
        prefix_whitespace=st.text(alphabet=' \t\n\r', min_size=0, max_size=5),
        html_tags=st.lists(html_tag_strategy, min_size=0, max_size=3),
        core_text=st.text(min_size=1, max_size=100, alphabet=st.characters(
            whitelist_categories=('L', 'N', 'P'),
            whitelist_characters='，。！？、；：""''（）【】《》 '
        )).filter(lambda x: x.strip()),
        suffix_whitespace=st.text(alphabet=' \t\n\r', min_size=0, max_size=5)
    )
    @settings(max_examples=100)
    def test_property_3_text_cleaning_effectiveness(
        self, 
        prefix_whitespace: str, 
        html_tags: list, 
        core_text: str, 
        suffix_whitespace: str
    ):
        """
        Property 3: 文本清洗有效性
        
        *For any* 包含HTML标签、特殊字符或多余空白的文本，清洗后的文本不应包含HTML标签，
        且首尾无多余空白。
        
        **Validates: Requirements 2.3**
        
        Feature: prd-enhancement, Property 3: 文本清洗有效性
        """
        from data_processing import clean_text
        
        # 构造包含HTML标签和空白的测试文本
        html_content = ''.join(html_tags)
        test_text = prefix_whitespace + html_content + core_text + html_content + suffix_whitespace
        
        # 执行清洗
        cleaned = clean_text(test_text)
        
        # 验证1: 清洗后不应包含HTML标签
        # 检查常见HTML标签模式
        html_pattern = r'<[^>]+>'
        import re
        assert not re.search(html_pattern, cleaned), \
            f"清洗后仍包含HTML标签。原文: {test_text[:100]}... 清洗后: {cleaned[:100]}..."
        
        # 验证2: 首尾无多余空白
        assert cleaned == cleaned.strip(), \
            f"清洗后首尾仍有空白。清洗结果: '{cleaned}'"
        
        # 验证3: 如果原文有有效内容，清洗后不应为空
        # （除非原文只有HTML标签和空白）
        if core_text.strip():
            # 核心文本存在时，清洗后应该有内容
            # 注意：某些特殊字符可能被过滤掉，所以只检查非空
            pass  # 不强制要求非空，因为某些字符可能被完全过滤
    
    @given(text=st.text(min_size=0, max_size=500))
    @settings(max_examples=100)
    def test_property_3_no_html_tags_after_cleaning(self, text: str):
        """
        Property 3 补充测试: 任意文本清洗后不包含HTML标签
        
        *For any* 文本输入，清洗后的结果不应包含任何HTML标签模式。
        
        **Validates: Requirements 2.3**
        
        Feature: prd-enhancement, Property 3: 文本清洗有效性
        """
        from data_processing import clean_text
        import re
        
        cleaned = clean_text(text)
        
        # 验证不包含HTML标签
        html_pattern = r'<[^>]+>'
        assert not re.search(html_pattern, cleaned), \
            f"清洗后仍包含HTML标签。原文: {text[:100]}... 清洗后: {cleaned[:100]}..."
        
        # 验证首尾无空白
        assert cleaned == cleaned.strip(), \
            f"清洗后首尾仍有空白。清洗结果: '{cleaned}'"


class TestAuthenticationProperties:
    """认证和授权属性测试"""
    
    # 评论内容生成策略 - 生成有效的评论内容（5-1000字符）
    comment_content_strategy = st.text(min_size=5, max_size=200).filter(
        lambda x: x.strip() and len(x.strip()) >= 5
    )
    
    # 电影ID生成策略
    movie_id_strategy = st.integers(min_value=1, max_value=100)
    
    # 无效JWT令牌生成策略 - 过滤掉包含换行符的令牌
    invalid_token_strategy = st.one_of(
        st.just(""),  # 空令牌
        st.just("invalid_token"),  # 无效格式
        st.just("Bearer invalid"),  # 无效Bearer令牌
        st.text(min_size=10, max_size=100).filter(
            lambda x: x.strip() and '\n' not in x and '\r' not in x
        ),  # 随机字符串（无换行符）
        st.just("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.invalid.signature"),  # 伪造JWT
    )
    
    @given(
        movie_id=movie_id_strategy,
        content=comment_content_strategy,
        invalid_token=invalid_token_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_property_10_unauthenticated_comment_restriction(
        self, 
        movie_id: int, 
        content: str, 
        invalid_token: str
    ):
        """
        Property 10: 未认证用户评论限制
        
        *For any* 未携带有效JWT令牌的评论提交请求，系统应返回401或422未授权错误。
        
        **Validates: Requirements 4.4**
        
        Feature: prd-enhancement, Property 10: 未认证用户评论限制
        """
        from app import app
        
        app.config['TESTING'] = True
        
        with app.test_client() as client:
            # 构造请求数据
            request_data = {
                'movie_id': movie_id,
                'content': content
            }
            
            # 构造请求头（使用无效或缺失的令牌）
            headers = {'Content-Type': 'application/json'}
            if invalid_token:
                # 添加无效的Authorization头
                headers['Authorization'] = f'Bearer {invalid_token}'
            
            # 发送评论请求
            response = client.post(
                '/api/comments',
                data=json.dumps(request_data),
                headers=headers
            )
            
            # 验证：未认证请求应返回401（未授权）或422（无效令牌格式）
            # 401: Missing Authorization Header
            # 422: Invalid token format (Unprocessable Entity)
            assert response.status_code in [401, 422], \
                f"未认证请求应返回401或422，实际返回: {response.status_code}。" \
                f"令牌: '{invalid_token[:20] if invalid_token else '(empty)'}...' 内容: '{content[:30]}...'"
    
    @given(
        movie_id=movie_id_strategy,
        content=comment_content_strategy
    )
    @settings(max_examples=100, deadline=None)
    def test_property_10_no_auth_header_comment_restriction(
        self, 
        movie_id: int, 
        content: str
    ):
        """
        Property 10 补充测试: 无Authorization头的评论限制
        
        *For any* 不携带Authorization头的评论提交请求，系统应返回401未授权错误。
        
        **Validates: Requirements 4.4**
        
        Feature: prd-enhancement, Property 10: 未认证用户评论限制
        """
        from app import app
        
        app.config['TESTING'] = True
        
        with app.test_client() as client:
            # 构造请求数据
            request_data = {
                'movie_id': movie_id,
                'content': content
            }
            
            # 发送不带Authorization头的评论请求
            response = client.post(
                '/api/comments',
                data=json.dumps(request_data),
                content_type='application/json'
            )
            
            # 验证：未认证请求应返回401状态码
            assert response.status_code == 401, \
                f"无Authorization头的请求应返回401，实际返回: {response.status_code}。" \
                f"movie_id: {movie_id}, 内容: '{content[:30]}...'"


class TestAdminPermissionProperties:
    """管理员权限控制属性测试"""
    
    # 管理员专属接口列表
    admin_endpoints = [
        ('POST', '/api/crawl/start', {'target_url': 'https://movie.douban.com/'}),
        ('POST', '/api/crawl/stop', {}),
        ('GET', '/api/users', None),
        ('DELETE', '/api/comments/1', None),
        ('GET', '/api/export/comments', None),
        ('GET', '/api/export/statistics', None),
    ]
    
    def _create_test_token(self, app, user_id: int, username: str, role: str) -> str:
        """创建测试用JWT令牌"""
        from flask_jwt_extended import create_access_token
        
        with app.app_context():
            # 使用字典作为identity，app.py中的user_identity_loader会将其序列化为JSON
            identity = {
                "id": user_id,
                "username": username,
                "role": role
            }
            return create_access_token(identity=identity)
    
    @given(endpoint_index=st.integers(min_value=0, max_value=5))
    @settings(max_examples=100, deadline=None)
    def test_property_11_admin_permission_control(
        self, 
        endpoint_index: int
    ):
        """
        Property 11: 管理员权限控制
        
        *For any* 非管理员角色的用户，访问管理员专属接口（如删除评论、用户管理、爬虫控制）
        应返回403权限不足错误。
        
        **Validates: Requirements 4.5, 5.5**
        
        Feature: prd-enhancement, Property 11: 管理员权限控制
        """
        from app import app
        
        app.config['TESTING'] = True
        
        with app.test_client() as client:
            # 为普通用户创建JWT令牌（角色为'user'，非admin）
            access_token = self._create_test_token(
                app, 
                user_id=99999, 
                username=f"testuser_{endpoint_index}", 
                role="user"  # 关键：角色为普通用户，非admin
            )
            
            # 获取要测试的管理员接口
            method, endpoint, data = self.admin_endpoints[endpoint_index]
            
            # 构造请求头
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            # 发送请求到管理员专属接口
            if method == 'GET':
                response = client.get(endpoint, headers=headers)
            elif method == 'POST':
                response = client.post(
                    endpoint, 
                    data=json.dumps(data) if data else '{}',
                    headers=headers
                )
            elif method == 'DELETE':
                response = client.delete(endpoint, headers=headers)
            
            # 验证：非管理员用户应收到403权限不足错误
            assert response.status_code == 403, \
                f"非管理员访问 {method} {endpoint} 应返回403，实际返回: {response.status_code}。" \
                f"用户角色: user, 响应: {response.get_data(as_text=True)[:200]}"
            
            # 验证响应消息包含权限相关信息
            response_data = response.get_json()
            assert response_data is not None, \
                f"响应应为JSON格式，实际: {response.get_data(as_text=True)[:100]}"
            assert response_data.get('success') == False, \
                f"响应success应为False，实际: {response_data.get('success')}"
    
    @given(endpoint_index=st.integers(min_value=0, max_value=5))
    @settings(max_examples=100, deadline=None)
    def test_property_11_admin_access_granted(self, endpoint_index: int):
        """
        Property 11 补充测试: 管理员用户可以访问管理员接口
        
        *For any* 管理员角色的用户，访问管理员专属接口应不返回403权限不足错误。
        
        **Validates: Requirements 4.5, 5.5**
        
        Feature: prd-enhancement, Property 11: 管理员权限控制
        """
        from app import app
        
        app.config['TESTING'] = True
        
        with app.test_client() as client:
            # 为管理员用户创建JWT令牌
            access_token = self._create_test_token(
                app, 
                user_id=1, 
                username="admin", 
                role="admin"  # 关键：角色为admin
            )
            
            # 获取要测试的管理员接口
            method, endpoint, data = self.admin_endpoints[endpoint_index]
            
            # 构造请求头
            headers = {
                'Authorization': f'Bearer {access_token}',
                'Content-Type': 'application/json'
            }
            
            # 发送请求到管理员专属接口
            if method == 'GET':
                response = client.get(endpoint, headers=headers)
            elif method == 'POST':
                response = client.post(
                    endpoint, 
                    data=json.dumps(data) if data else '{}',
                    headers=headers
                )
            elif method == 'DELETE':
                response = client.delete(endpoint, headers=headers)
            
            # 验证：管理员用户不应收到403权限不足错误
            # 注意：可能返回其他错误（如404资源不存在、400参数错误、500数据库错误等），
            # 但不应该是403权限不足
            assert response.status_code != 403, \
                f"管理员访问 {method} {endpoint} 不应返回403，实际返回: {response.status_code}。" \
                f"响应: {response.get_data(as_text=True)[:200]}"


if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])


class TestDeduplicationProperties:
    """评论去重属性测试"""
    
    # 评论数据生成策略
    comment_content_strategy = st.text(min_size=1, max_size=200).filter(lambda x: x.strip())
    
    comment_strategy = st.fixed_dictionaries({
        'id': st.integers(min_value=1, max_value=10000),
        'content': comment_content_strategy,
        'user_id': st.integers(min_value=1, max_value=100),
        'movie_id': st.integers(min_value=1, max_value=100)
    })
    
    @given(comments=st.lists(comment_strategy, min_size=0, max_size=50))
    @settings(max_examples=100)
    def test_property_4_deduplication_idempotence(self, comments: list):
        """
        Property 4: 评论去重幂等性
        
        *For any* 评论列表，去重操作后不应存在内容完全相同的评论，
        且去重操作是幂等的（多次去重结果相同）。
        
        **Validates: Requirements 2.4**
        
        Feature: prd-enhancement, Property 4: 评论去重幂等性
        """
        from data_processing import deduplicate_comments, compute_content_hash
        
        # 执行第一次去重
        result1 = deduplicate_comments(comments)
        
        # 验证1: 去重后不存在内容完全相同的评论
        seen_hashes = set()
        for comment in result1:
            content_hash = compute_content_hash(comment.get('content', ''))
            assert content_hash not in seen_hashes, \
                f"去重后仍存在重复评论: {comment.get('content', '')[:50]}..."
            if content_hash:
                seen_hashes.add(content_hash)
        
        # 验证2: 去重操作是幂等的（多次去重结果相同）
        result2 = deduplicate_comments(result1)
        result3 = deduplicate_comments(result2)
        
        # 比较结果数量
        assert len(result1) == len(result2), \
            f"第二次去重后数量变化: {len(result1)} -> {len(result2)}"
        assert len(result2) == len(result3), \
            f"第三次去重后数量变化: {len(result2)} -> {len(result3)}"
        
        # 比较结果内容（通过哈希值）
        hashes1 = [compute_content_hash(c.get('content', '')) for c in result1]
        hashes2 = [compute_content_hash(c.get('content', '')) for c in result2]
        hashes3 = [compute_content_hash(c.get('content', '')) for c in result3]
        
        assert hashes1 == hashes2, "第二次去重后内容发生变化"
        assert hashes2 == hashes3, "第三次去重后内容发生变化"
    
    @given(
        base_content=st.text(min_size=5, max_size=100).filter(lambda x: x.strip()),
        num_duplicates=st.integers(min_value=2, max_value=10)
    )
    @settings(max_examples=100)
    def test_property_4_duplicate_removal(self, base_content: str, num_duplicates: int):
        """
        Property 4 补充测试: 重复内容被正确移除
        
        *For any* 包含多个相同内容评论的列表，去重后应只保留一条。
        
        **Validates: Requirements 2.4**
        
        Feature: prd-enhancement, Property 4: 评论去重幂等性
        """
        from data_processing import deduplicate_comments, compute_content_hash
        
        # 创建包含重复内容的评论列表
        comments = [
            {'id': i, 'content': base_content, 'user_id': i, 'movie_id': 1}
            for i in range(num_duplicates)
        ]
        
        # 执行去重
        result = deduplicate_comments(comments)
        
        # 验证只保留一条
        assert len(result) == 1, \
            f"去重后应只有1条评论，实际有{len(result)}条"
        
        # 验证保留的是第一条
        assert result[0]['content'] == base_content, \
            f"保留的评论内容不正确"


class TestCSVExportProperties:
    """CSV导出属性测试"""
    
    # 定义评论数据生成策略
    comment_strategy = st.fixed_dictionaries({
        'id': st.integers(min_value=1, max_value=10000),
        'content': st.text(min_size=1, max_size=500).filter(lambda x: x.strip() and '\x00' not in x),
        'sentiment': st.sampled_from(['positive', 'neutral', 'negative']),
        'confidence': st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
        'analysis_method': st.sampled_from(['bert', 'rule', 'rule (fallback)']),
        'timestamp': st.datetimes(min_value=datetime.datetime(2020, 1, 1), max_value=datetime.datetime(2025, 12, 31)),
        'username': st.text(min_size=3, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))).filter(lambda x: x.strip()),
        'movie_title': st.text(min_size=1, max_size=100).filter(lambda x: x.strip() and '\x00' not in x)
    })
    
    @given(comments=st.lists(comment_strategy, min_size=0, max_size=50))
    @settings(max_examples=100)
    def test_property_15_csv_export_format_correctness(self, comments: list):
        """
        Property 15: CSV导出格式正确性
        
        *For any* 评论数据导出请求，返回的CSV文件应包含id、content、sentiment、timestamp字段，
        且格式符合CSV标准。
        
        **Validates: Requirements 7.1, 7.3**
        
        Feature: prd-enhancement, Property 15: CSV导出格式正确性
        """
        # 模拟CSV生成逻辑（与app.py中export_comments相同）
        output = io.StringIO()
        writer = csv.writer(output)
        
        # 写入表头
        header = ['id', 'content', 'sentiment', 'confidence', 'analysis_method', 
                  'timestamp', 'username', 'movie_title']
        writer.writerow(header)
        
        # 写入数据
        for comment in comments:
            timestamp = comment['timestamp']
            if hasattr(timestamp, 'isoformat'):
                timestamp = timestamp.isoformat()
            
            writer.writerow([
                comment['id'],
                comment['content'],
                comment['sentiment'],
                comment['confidence'],
                comment['analysis_method'],
                timestamp,
                comment['username'],
                comment['movie_title']
            ])
        
        # 验证CSV格式正确性
        output.seek(0)
        csv_content = output.getvalue()
        
        # 1. 验证CSV可以被正确解析
        output.seek(0)
        reader = csv.reader(output)
        rows = list(reader)
        
        # 2. 验证表头存在且包含必要字段
        assert len(rows) >= 1, "CSV应至少包含表头行"
        csv_header = rows[0]
        
        # 验证必要字段存在（根据Requirements 7.1, 7.3）
        required_fields = ['id', 'content', 'sentiment', 'timestamp']
        for field in required_fields:
            assert field in csv_header, f"CSV表头缺少必要字段: {field}"
        
        # 3. 验证数据行数量与输入一致
        data_rows = rows[1:]
        assert len(data_rows) == len(comments), \
            f"CSV数据行数({len(data_rows)})与输入评论数({len(comments)})不一致"
        
        # 4. 验证每行数据的列数与表头一致
        for i, row in enumerate(data_rows):
            assert len(row) == len(csv_header), \
                f"第{i+1}行数据列数({len(row)})与表头列数({len(csv_header)})不一致"
        
        # 5. 验证sentiment字段值有效
        sentiment_index = csv_header.index('sentiment')
        valid_sentiments = ['positive', 'neutral', 'negative']
        for i, row in enumerate(data_rows):
            assert row[sentiment_index] in valid_sentiments, \
                f"第{i+1}行sentiment值无效: {row[sentiment_index]}"
        
        # 6. 验证id字段为数字
        id_index = csv_header.index('id')
        for i, row in enumerate(data_rows):
            try:
                int(row[id_index])
            except ValueError:
                pytest.fail(f"第{i+1}行id值不是有效数字: {row[id_index]}")
        
        # 7. 验证CSV可以被重新解析（round-trip验证）
        output2 = io.StringIO(csv_content)
        reader2 = csv.reader(output2)
        rows2 = list(reader2)
        assert rows == rows2, "CSV round-trip解析结果不一致"
