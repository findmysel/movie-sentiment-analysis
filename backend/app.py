# -*- coding: utf-8 -*-
from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS
import logging
import os
import sys
import json
import time
import threading
import requests
import bcrypt
import csv
import io
import random
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
import datetime
import pymysql
from pymysql.cursors import DictCursor
import openai
from bs4 import BeautifulSoup

# 导入BERT情感分析模块
from sentiment_analyzer import (
    BertSentimentAnalyzer,
    RuleBasedAnalyzer,
    get_sentiment_analyzer,
    analyze_sentiment_bert,
    analyze_sentiment_batch
)

# 导入数据处理模块
from data_processing import (
    clean_text,
    compute_content_hash,
    deduplicate_comments,
    is_duplicate_comment,
    get_existing_comment_hashes,
    clean_and_validate_comment
)

# 导入电影数据
from movie_data import CHINESE_MOVIES, SAMPLE_COMMENTS

# 定义全局logging
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s - %(levelname)s - %(message)s', 
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

# 设置全局异常捕获
def global_exception_handler(exctype, value, traceback):
    logging.critical("未捕获的全局异常", exc_info=(exctype, value, traceback))
sys.excepthook = global_exception_handler

# 严格按照如下方式配置静态资源
app = Flask(__name__, static_folder='../frontend/public', static_url_path='/')
CORS(app)

# JWT配置
app.config['JWT_SECRET_KEY'] = 'movie-sentiment-analysis-secret-key'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = datetime.timedelta(hours=24)
jwt = JWTManager(app)

# JWT回调配置 - 支持字典identity
@jwt.user_identity_loader
def user_identity_lookup(user):
    """Convert user object to JSON string as identity"""
    if isinstance(user, dict):
        return json.dumps(user)
    return str(user)

@jwt.user_lookup_loader
def user_lookup_callback(_jwt_header, jwt_data):
    """Load user info from JWT data"""
    identity = jwt_data["sub"]
    if isinstance(identity, str):
        try:
            return json.loads(identity)
        except json.JSONDecodeError:
            return {"id": identity, "username": identity, "role": "user"}
    return identity

def get_current_user_dict():
    """Get current user info as dictionary"""
    identity = get_jwt_identity()
    if isinstance(identity, str):
        try:
            return json.loads(identity)
        except json.JSONDecodeError:
            return {"id": identity, "username": identity, "role": "user"}
    return identity

# 数据库配置 - 从环境变量获取MySQL连接信息
DB_CONFIG = {
    'database': os.getenv('DB_NAME', 'movie_sentiment'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', '123456'),
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', '3306')),
    'charset': 'utf8mb4',
    'cursorclass': DictCursor
}

# AI模型配置 - GLM-4-Flash
openai_client = openai.OpenAI(
    api_key="d81e40d4aa964c16a6a0c94bbbe196d3.u9RMeNOjKxUCquon",
    base_url="https://open.bigmodel.cn/api/paas/v4/"
)

# 爬虫任务控制
crawler_thread = None
crawler_running = False
crawler_lock = threading.Lock()
crawler_status = {
    'running': False,
    'start_time': None,
    'end_time': None,
    'pages_crawled': 0,
    'comments_collected': 0,
    'error_message': None,
    'current_page': 0,
    'target_url': None
}

# 模型状态管理 - 使用BERT模型
bert_analyzer = get_sentiment_analyzer()
model_status = bert_analyzer.get_status()

def get_db_connection():
    """获取数据库连接"""
    try:
        conn = pymysql.connect(**DB_CONFIG)
        return conn
    except pymysql.Error as e:
        logging.error(f"数据库连接失败: {str(e)}")
        return None

def init_database():
    """初始化MySQL数据库"""
    max_retries = 3
    retry_delay = 1
    
    for attempt in range(max_retries):
        try:
            logging.info(f"数据库初始化尝试 {attempt + 1}/{max_retries}")
            
            conn = get_db_connection()
            if not conn:
                raise Exception("无法连接到数据库")
                
            cursor = conn.cursor()
            
            # 创建用户表
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role VARCHAR(20) NOT NULL DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            ''')
            
            # 创建电影表
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS movies (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(200) NOT NULL,
                description TEXT,
                poster_url TEXT,
                release_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            ''')
            
            # 创建评论表
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS comments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                movie_id INT NOT NULL,
                content TEXT NOT NULL,
                sentiment VARCHAR(20) NOT NULL,
                confidence FLOAT DEFAULT 0.0,
                analysis_method VARCHAR(50) DEFAULT 'bert',
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            ''')
            
            # 创建模型配置表
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS models (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                path TEXT NOT NULL,
                status VARCHAR(20) NOT NULL DEFAULT 'inactive',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            ''')
            
            # 创建索引
            try:
                cursor.execute("CREATE INDEX idx_comments_movie_id ON comments(movie_id)")
            except pymysql.Error:
                pass
            try:
                cursor.execute("CREATE INDEX idx_comments_user_id ON comments(user_id)")
            except pymysql.Error:
                pass
            try:
                cursor.execute("CREATE INDEX idx_comments_timestamp ON comments(timestamp)")
            except pymysql.Error:
                pass
            try:
                cursor.execute("CREATE INDEX idx_comments_sentiment ON comments(sentiment)")
            except pymysql.Error:
                pass
            
            # 检查是否存在默认管理员账户
            cursor.execute("SELECT * FROM users WHERE username = %s", ('admin',))
            if not cursor.fetchone():
                hashed_password = bcrypt.hashpw('123456'.encode('utf-8'), bcrypt.gensalt())
                cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
                              ('admin', hashed_password.decode('utf-8'), 'admin'))
                logging.info("创建默认管理员账户: admin/123456")

            # 添加示例电影数据（使用100部中文电影）
            cursor.execute("SELECT COUNT(*) as count FROM movies")
            result = cursor.fetchone()
            count = result['count'] if isinstance(result, dict) else result[0]
            if count == 0:
                # CHINESE_MOVIES是3元组格式：(title, desc, release_date)
                # 使用ui-avatars.com生成基于电影名称的海报图片
                # 这个服务可以根据文字生成彩色背景的图片，每部电影都有独特的颜色
                movies_with_posters = []
                colors = ['1abc9c', '2ecc71', '3498db', '9b59b6', 'e74c3c', 'e67e22', 'f1c40f', '34495e', '16a085', '27ae60', '2980b9', '8e44ad', 'c0392b', 'd35400', 'f39c12', '2c3e50']
                
                for idx, (title, desc, release_date) in enumerate(CHINESE_MOVIES):
                    # 使用电影名称的前两个字作为显示文字
                    display_name = title[:2] if len(title) >= 2 else title
                    # 根据索引选择颜色，确保每部电影颜色不同
                    bg_color = colors[idx % len(colors)]
                    # 生成海报URL
                    poster_url = f'https://ui-avatars.com/api/?name={display_name}&size=300&background={bg_color}&color=fff&font-size=0.4&bold=true&format=svg'
                    movies_with_posters.append((title, desc, poster_url, release_date))
                
                cursor.executemany(
                    "INSERT INTO movies (title, description, poster_url, release_date) VALUES (%s, %s, %s, %s)", 
                    movies_with_posters
                )
                logging.info(f"添加{len(CHINESE_MOVIES)}部中文电影数据")
                
                # 获取管理员ID用于添加示例评论
                cursor.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1")
                admin_result = cursor.fetchone()
                admin_id = admin_result['id'] if isinstance(admin_result, dict) else admin_result[0]
                
                # 为每部电影生成随机评论
                all_comments = []
                for movie_id in range(1, len(CHINESE_MOVIES) + 1):
                    # 每部电影生成3-6条评论
                    num_comments = random.randint(3, 6)
                    
                    # 随机选择评论类型分布（正面为主）
                    for _ in range(num_comments):
                        sentiment_type = random.choices(
                            ['positive', 'neutral', 'negative'],
                            weights=[0.7, 0.2, 0.1]  # 70%正面, 20%中性, 10%负面
                        )[0]
                        
                        comment = random.choice(SAMPLE_COMMENTS[sentiment_type])
                        confidence = random.uniform(0.75, 0.98) if sentiment_type == 'positive' else \
                                    random.uniform(0.55, 0.75) if sentiment_type == 'neutral' else \
                                    random.uniform(0.60, 0.85)
                        
                        all_comments.append((admin_id, movie_id, comment, sentiment_type, round(confidence, 2)))
                
                cursor.executemany(
                    "INSERT INTO comments (user_id, movie_id, content, sentiment, confidence) VALUES (%s, %s, %s, %s, %s)",
                    all_comments
                )
                logging.info(f"添加{len(all_comments)}条示例评论数据")
                
            conn.commit()
            cursor.close()
            conn.close()
            logging.info("数据库初始化成功")
            return True
            
        except Exception as e:
            logging.error(f"数据库初始化失败 (尝试 {attempt + 1}): {str(e)}")
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
                retry_delay *= 2
            else:
                logging.critical("数据库初始化最终失败，系统可能无法正常运行")
                return False

def analyze_sentiment(text):
    """使用BERT模型进行情感分析"""
    try:
        result = bert_analyzer.analyze(text)
        return result.get('sentiment', 'neutral')
    except Exception as e:
        logging.error(f"BERT情感分析失败: {str(e)}")
        return rule_based_sentiment_analysis(text)

def rule_based_sentiment_analysis(text):
    """规则降级处理 - 简单的基于关键词的情感分析"""
    try:
        positive_words = ["好", "棒", "喜欢", "爱", "精彩", "优秀", "推荐", "赞", "感人", 
                         "震撼", "经典", "值得", "满意", "享受", "美", "帅", "酷", "完美",
                         "出色", "杰出", "卓越", "惊艳", "动人", "温暖", "治愈", "励志"]
        
        negative_words = ["差", "烂", "糟", "讨厌", "失望", "浪费", "无聊", "枯燥", "乏味", "难看", 
                         "垃圾", "弱", "无趣", "尴尬", "令人失望", "不值", "后悔", "恶心", "愚蠢",
                         "糟糕", "可怕", "恐怖", "悲伤", "痛苦", "愤怒", "厌恶", "恶劣"]
        
        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)
        
        if positive_count > negative_count:
            return "positive"
        elif negative_count > positive_count:
            return "negative"
        else:
            return "neutral"
            
    except Exception as e:
        logging.error(f"规则降级处理失败: {str(e)}")
        return "neutral"

def crawl_douban_movie(conn, admin_id, movie_id):
    """从豆瓣电影获取电影详情"""
    try:
        url = f"https://movie.douban.com/subject/{movie_id}/"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        title = soup.find('span', property='v:itemreviewed').text.strip()
        description = soup.find('span', property='v:summary').text.strip()
        poster_url = soup.find('img', property='v:image')['src']
        release_date = soup.find('span', property='v:initialReleaseDate').text.strip()[:10]
        
        description = clean_text(description)
        
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO movies (title, description, poster_url, release_date) VALUES (%s, %s, %s, %s)",
            (title, description, poster_url, release_date)
        )
        db_movie_id = cursor.lastrowid
        conn.commit()
        
        comments_url = f"https://movie.douban.com/subject/{movie_id}/comments"
        response = requests.get(comments_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        comment_items = soup.find_all('div', class_='comment-item')
        
        existing_hashes = get_existing_comment_hashes(cursor, db_movie_id)
        
        for item in comment_items[:20]:
            raw_content = item.find('span', class_='short').text.strip()
            content = clean_and_validate_comment(raw_content)
            if not content:
                continue
            
            if is_duplicate_comment(content, existing_hashes):
                continue
            
            existing_hashes.add(compute_content_hash(content))
            sentiment = analyze_sentiment(content)
            
            cursor.execute(
                "INSERT INTO comments (user_id, movie_id, content, sentiment) VALUES (%s, %s, %s, %s)",
                (admin_id, db_movie_id, content, sentiment)
            )
        
        conn.commit()
        cursor.close()
        return True
        
    except Exception as e:
        logging.error(f"爬取豆瓣电影失败: {str(e)}")
        return False

def crawl_maoyan_movie(conn, admin_id, movie_id):
    """从猫眼电影获取电影详情"""
    try:
        url = f"https://www.maoyan.com/films/{movie_id}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        title = soup.find('h1', class_='name').text.strip()
        description = soup.find('div', class_='dra').text.strip()
        poster_url = soup.find('img', class_='avatar')['src']
        release_date = soup.find('li', class_='ellipsis').text.strip()[:10]
        
        description = clean_text(description)
        
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO movies (title, description, poster_url, release_date) VALUES (%s, %s, %s, %s)",
            (title, description, poster_url, release_date)
        )
        db_movie_id = cursor.lastrowid
        conn.commit()
        
        comments_url = f"https://www.maoyan.com/films/{movie_id}/comments"
        response = requests.get(comments_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        comment_items = soup.find_all('div', class_='comment-content')
        
        existing_hashes = get_existing_comment_hashes(cursor, db_movie_id)
        
        for item in comment_items[:20]:
            raw_content = item.find('div', class_='comment-con').text.strip()
            content = clean_and_validate_comment(raw_content)
            if not content:
                continue
            
            if is_duplicate_comment(content, existing_hashes):
                continue
            
            existing_hashes.add(compute_content_hash(content))
            sentiment = analyze_sentiment(content)
            
            cursor.execute(
                "INSERT INTO comments (user_id, movie_id, content, sentiment) VALUES (%s, %s, %s, %s)",
                (admin_id, db_movie_id, content, sentiment)
            )
        
        conn.commit()
        cursor.close()
        return True
        
    except Exception as e:
        logging.error(f"爬取猫眼电影失败: {str(e)}")
        return False


def crawl_movie_comments(target_url):
    """优化的爬虫函数"""
    global crawler_running, crawler_status
    
    logging.info(f"开始爬取电影评论: {target_url}")
    
    with crawler_lock:
        crawler_status.update({
            'running': True,
            'start_time': datetime.datetime.now().isoformat(),
            'end_time': None,
            'pages_crawled': 0,
            'comments_collected': 0,
            'error_message': None,
            'current_page': 0,
            'target_url': target_url
        })
    
    try:
        conn = get_db_connection()
        if not conn:
            raise Exception("无法连接到数据库")
            
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1")
        admin_result = cursor.fetchone()
        if not admin_result:
            error_msg = "未找到管理员账户"
            logging.error(error_msg)
            with crawler_lock:
                crawler_status.update({
                    'running': False,
                    'error_message': error_msg,
                    'end_time': datetime.datetime.now().isoformat()
                })
            return
            
        admin_id = admin_result[0] if isinstance(admin_result, tuple) else admin_result['id']
        
        douban_movie_ids = [
            '1292052', '1291546', '1292720', '1292722', '1291561', 
            '1292001', '1292064', '1291549', '1291560', '1291841'
        ]
        
        maoyan_movie_ids = [
            '248172', '248700', '249342', '249895', '249896'
        ]
        
        for i, movie_id in enumerate(douban_movie_ids):
            if not crawler_running:
                break
                
            with crawler_lock:
                crawler_status['current_page'] = i + 1
                
            if crawl_douban_movie(conn, admin_id, movie_id):
                with crawler_lock:
                    crawler_status['pages_crawled'] = i + 1
                    crawler_status['comments_collected'] += 20
                    
            time.sleep(1)
            
        for i, movie_id in enumerate(maoyan_movie_ids):
            if not crawler_running:
                break
                
            with crawler_lock:
                crawler_status['current_page'] = len(douban_movie_ids) + i + 1
                
            if crawl_maoyan_movie(conn, admin_id, movie_id):
                with crawler_lock:
                    crawler_status['pages_crawled'] = len(douban_movie_ids) + i + 1
                    crawler_status['comments_collected'] += 20
                    
            time.sleep(1)
            
        cursor.close()
        conn.close()
        
        with crawler_lock:
            crawler_status.update({
                'running': False,
                'end_time': datetime.datetime.now().isoformat()
            })
        
        logging.info(f"爬虫任务完成")
        crawler_running = False
        
    except Exception as e:
        error_msg = f"爬虫线程异常: {str(e)}"
        logging.error(error_msg)
        with crawler_lock:
            crawler_status.update({
                'running': False,
                'error_message': error_msg,
                'end_time': datetime.datetime.now().isoformat()
            })
        crawler_running = False

# 用户注册接口
@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "请求数据不能为空"}), 400
            
        username = data.get('username', '').strip()
        password = data.get('password', '')
        role = data.get('role', 'user')
        
        if not username or not password:
            return jsonify({"success": False, "message": "用户名和密码不能为空"}), 400
        
        if len(username) < 3 or len(username) > 20:
            return jsonify({"success": False, "message": "用户名长度必须在3-20个字符之间"}), 400
            
        if len(password) < 6:
            return jsonify({"success": False, "message": "密码长度不能少于6个字符"}), 400
        
        if role == 'admin':
            return jsonify({"success": False, "message": "无权创建管理员账户"}), 403
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "用户名已存在"}), 400
        
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
            (username, hashed_password.decode('utf-8'), role)
        )
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "message": "注册成功"}), 201
    except Exception as e:
        logging.error(f"注册失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500

# 用户登录接口
@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "请求数据不能为空"}), 400
            
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return jsonify({"success": False, "message": "用户名和密码不能为空"}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, username, password, role FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if not user:
            return jsonify({"success": False, "message": "用户名或密码错误"}), 401
        
        user_id = user['id'] if isinstance(user, dict) else user[0]
        user_name = user['username'] if isinstance(user, dict) else user[1]
        user_pwd = user['password'] if isinstance(user, dict) else user[2]
        user_role = user['role'] if isinstance(user, dict) else user[3]
        
        if bcrypt.checkpw(password.encode('utf-8'), user_pwd.encode('utf-8')):
            access_token = create_access_token(identity={
                "id": user_id,
                "username": user_name,
                "role": user_role
            })
            
            return jsonify({
                "success": True,
                "message": "登录成功",
                "token": access_token,
                "user": {
                    "id": user_id,
                    "username": user_name,
                    "role": user_role
                }
            }), 200
        else:
            return jsonify({"success": False, "message": "用户名或密码错误"}), 401
    except Exception as e:
        logging.error(f"登录失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500


# 获取评论列表
@app.route('/api/comments', methods=['GET'])
def get_comments():
    try:
        movie_id = request.args.get('movie_id')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        
        per_page = min(per_page, 100)
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        query = """
        SELECT c.id, c.content, c.sentiment, c.timestamp, c.movie_id, u.username, m.title as movie_title
        FROM comments c
        JOIN users u ON c.user_id = u.id
        JOIN movies m ON c.movie_id = m.id
        """
        
        params = []
        if movie_id:
            query += " WHERE c.movie_id = %s"
            params.append(movie_id)
        
        query += " ORDER BY c.timestamp DESC LIMIT %s OFFSET %s"
        params.extend([per_page, (page - 1) * per_page])
        
        cursor.execute(query, params)
        comments = [dict(row) for row in cursor.fetchall()]
        
        count_query = "SELECT COUNT(*) as count FROM comments c"
        if movie_id:
            count_query += " WHERE c.movie_id = %s"
            cursor.execute(count_query, [movie_id])
        else:
            cursor.execute(count_query)
            
        result = cursor.fetchone()
        total = result['count'] if isinstance(result, dict) else result[0]
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True, 
            "comments": comments,
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total,
                "pages": (total + per_page - 1) // per_page
            }
        }), 200
    except Exception as e:
        logging.error(f"获取评论失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500

# 提交评论
@app.route('/api/comments', methods=['POST'])
@jwt_required()
def post_comment():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "请求数据不能为空"}), 400
            
        movie_id = data.get('movie_id')
        content = data.get('content', '').strip()
        
        if not movie_id or not content:
            return jsonify({"success": False, "message": "电影ID和评论内容不能为空"}), 400
        
        if len(content) < 5:
            return jsonify({"success": False, "message": "评论内容至少需要5个字符"}), 400
            
        if len(content) > 1000:
            return jsonify({"success": False, "message": "评论内容不能超过1000个字符"}), 400
        
        current_user = get_current_user_dict()
        user_id = current_user.get('id')
        
        sentiment = analyze_sentiment(content)
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM movies WHERE id = %s", (movie_id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "电影不存在"}), 404
        
        cursor.execute(
            "INSERT INTO comments (user_id, movie_id, content, sentiment) VALUES (%s, %s, %s, %s)",
            (user_id, movie_id, content, sentiment)
        )
        comment_id = cursor.lastrowid
        conn.commit()
        
        cursor.execute("SELECT username FROM users WHERE id = %s", (user_id,))
        result = cursor.fetchone()
        username = result['username'] if isinstance(result, dict) else result[0]
        
        cursor.execute("SELECT title FROM movies WHERE id = %s", (movie_id,))
        result = cursor.fetchone()
        movie_title = result['title'] if isinstance(result, dict) else result[0]
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": "评论提交成功",
            "comment": {
                "id": comment_id,
                "content": content,
                "sentiment": sentiment,
                "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "username": username,
                "movie_title": movie_title
            }
        }), 201
    except Exception as e:
        logging.error(f"提交评论失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500

# 情感分析接口
@app.route('/api/analyze', methods=['POST'])
def analyze():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "请求数据不能为空"}), 400
            
        text = data.get('text', '').strip()
        
        if not text:
            return jsonify({"success": False, "message": "文本内容不能为空"}), 400
        
        if len(text) > 1000:
            return jsonify({"success": False, "message": "文本内容不能超过1000个字符"}), 400
        
        method = data.get('method', 'auto')
        
        if method == 'rule':
            rule_analyzer = RuleBasedAnalyzer()
            result = rule_analyzer.analyze(text)
            sentiment = result['sentiment']
            confidence = result['confidence']
            analysis_method = "rule"
        else:
            try:
                result = bert_analyzer.analyze(text)
                sentiment = result['sentiment']
                confidence = result['confidence']
                analysis_method = result.get('method', 'bert')
            except Exception as e:
                logging.error(f"模型分析失败，降级到规则分析: {str(e)}")
                rule_analyzer = RuleBasedAnalyzer()
                result = rule_analyzer.analyze(text)
                sentiment = result['sentiment']
                confidence = result['confidence']
                analysis_method = "rule (fallback)"
        
        current_status = bert_analyzer.get_status()
        
        return jsonify({
            "success": True,
            "sentiment": sentiment,
            "confidence": confidence,
            "text": text,
            "method": analysis_method,
            "model_status": current_status
        }), 200
    except Exception as e:
        logging.error(f"情感分析失败: {str(e)}")
        return jsonify({
            "success": False, 
            "message": "服务器错误",
            "model_status": bert_analyzer.get_status()
        }), 500

# 批量情感分析接口
@app.route('/api/analyze/batch', methods=['POST'])
def analyze_batch():
    """批量分析多条文本的情感"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "message": "请求数据不能为空"}), 400
        
        texts = data.get('texts', [])
        
        if not texts:
            return jsonify({"success": False, "message": "文本列表不能为空"}), 400
        
        if not isinstance(texts, list):
            return jsonify({"success": False, "message": "texts必须是数组"}), 400
        
        max_batch_size = 100
        if len(texts) > max_batch_size:
            return jsonify({
                "success": False, 
                "message": f"批量处理最多支持{max_batch_size}条文本"
            }), 400
        
        for i, text in enumerate(texts):
            if not isinstance(text, str):
                return jsonify({
                    "success": False, 
                    "message": f"第{i+1}条文本格式错误"
                }), 400
            if len(text) > 1000:
                return jsonify({
                    "success": False, 
                    "message": f"第{i+1}条文本超过1000字符限制"
                }), 400
        
        results = bert_analyzer.analyze_batch(texts)
        
        return jsonify({
            "success": True,
            "results": results,
            "total": len(texts),
            "processed": len(results),
            "model_status": bert_analyzer.get_status()
        }), 200
        
    except Exception as e:
        logging.error(f"批量情感分析失败: {str(e)}")
        return jsonify({
            "success": False, 
            "message": "服务器错误",
            "model_status": bert_analyzer.get_status()
        }), 500


# 启动爬虫任务
@app.route('/api/crawl/start', methods=['POST'])
@jwt_required()
def start_crawl():
    global crawler_thread, crawler_running
    
    try:
        current_user = get_current_user_dict()
        if current_user.get('role') != 'admin':
            return jsonify({"success": False, "message": "权限不足"}), 403
        
        data = request.get_json() or {}
        target_url = data.get('target_url', 'https://movie.douban.com/')
        
        with crawler_lock:
            if crawler_running:
                return jsonify({"success": False, "message": "爬虫任务已在运行中"}), 400
            
            crawler_running = True
        
        crawler_thread = threading.Thread(target=crawl_movie_comments, args=(target_url,))
        crawler_thread.daemon = True
        crawler_thread.start()
        
        return jsonify({"success": True, "message": "爬虫任务已启动"}), 200
    except Exception as e:
        logging.error(f"启动爬虫失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500

# 停止爬虫任务
@app.route('/api/crawl/stop', methods=['POST'])
@jwt_required()
def stop_crawl():
    global crawler_running
    
    try:
        current_user = get_current_user_dict()
        if current_user.get('role') != 'admin':
            return jsonify({"success": False, "message": "权限不足"}), 403
        
        with crawler_lock:
            if not crawler_running:
                return jsonify({"success": False, "message": "没有正在运行的爬虫任务"}), 400
            
            crawler_running = False
        
        return jsonify({"success": True, "message": "爬虫任务已停止"}), 200
    except Exception as e:
        logging.error(f"停止爬虫失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500

# 获取爬虫任务状态
@app.route('/api/crawl/status', methods=['GET'])
def get_crawl_status():
    try:
        with crawler_lock:
            status_copy = crawler_status.copy()
        
        return jsonify({
            "success": True,
            "status": status_copy
        }), 200
    except Exception as e:
        logging.error(f"获取爬虫状态失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500

# 获取电影列表
@app.route('/api/movies', methods=['GET'])
def get_movies():
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, title, description, poster_url, release_date, created_at
            FROM movies ORDER BY id
        """)
        
        movies = []
        for row in cursor.fetchall():
            movie = dict(row)
            movie['id'] = movie.get('id', 0)
            movie['title'] = movie.get('title', '')
            movie['description'] = movie.get('description', '')
            movie['poster_url'] = movie.get('poster_url', 'https://picsum.photos/300/450?random=0')
            movie['release_date'] = movie.get('release_date', '').isoformat() if movie.get('release_date') else ''
            movie['created_at'] = movie.get('created_at', '').isoformat() if movie.get('created_at') else ''
            
            try:
                cursor.execute("""
                    SELECT sentiment, COUNT(*) as count 
                    FROM comments WHERE movie_id = %s GROUP BY sentiment
                """, (movie['id'],))
                
                sentiment_stats = {"positive": 0, "neutral": 0, "negative": 0, "total": 0}
                
                for stat_row in cursor.fetchall():
                    sentiment = stat_row['sentiment']
                    count = stat_row['count']
                    if sentiment in sentiment_stats:
                        sentiment_stats[sentiment] = count
                        sentiment_stats["total"] += count
                
                movie['sentiment_stats'] = sentiment_stats
            except Exception as e:
                logging.error(f"获取电影 {movie['id']} 的情感统计失败: {str(e)}")
                movie['sentiment_stats'] = {"positive": 0, "neutral": 0, "negative": 0, "total": 0}
            
            movies.append(movie)
        
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "movies": movies}), 200
    except Exception as e:
        logging.error(f"获取电影列表失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500

# 获取电影详情
@app.route('/api/movies/<int:movie_id>', methods=['GET'])
def get_movie_detail(movie_id):
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM movies WHERE id = %s", (movie_id,))
        movie_row = cursor.fetchone()
        
        if not movie_row:
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "电影不存在"}), 404
            
        movie = dict(movie_row)
        
        if movie.get('release_date'):
            movie['release_date'] = movie['release_date'].isoformat()
        if movie.get('created_at'):
            movie['created_at'] = movie['created_at'].isoformat()
        
        try:
            cursor.execute("""
                SELECT c.id, c.content, c.sentiment, c.timestamp, u.username
                FROM comments c JOIN users u ON c.user_id = u.id
                WHERE c.movie_id = %s ORDER BY c.timestamp DESC LIMIT 50
            """, (movie_id,))
            
            comments = []
            for row in cursor.fetchall():
                comment = dict(row)
                if comment.get('timestamp'):
                    comment['timestamp'] = comment['timestamp'].isoformat()
                comments.append(comment)
            
            movie['comments'] = comments
        except Exception as e:
            logging.error(f"获取电影 {movie_id} 的评论失败: {str(e)}")
            movie['comments'] = []
        
        try:
            cursor.execute("""
                SELECT sentiment, COUNT(*) as count 
                FROM comments WHERE movie_id = %s GROUP BY sentiment
            """, (movie_id,))
            
            sentiment_stats = {"positive": 0, "neutral": 0, "negative": 0, "total": 0}
            
            for row in cursor.fetchall():
                sentiment = row['sentiment']
                count = row['count']
                if sentiment in sentiment_stats:
                    sentiment_stats[sentiment] = count
                    sentiment_stats["total"] += count
            
            movie['sentiment_stats'] = sentiment_stats
        except Exception as e:
            logging.error(f"获取电影 {movie_id} 的情感统计失败: {str(e)}")
            movie['sentiment_stats'] = {"positive": 0, "neutral": 0, "negative": 0, "total": 0}
        
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "movie": movie}), 200
    except Exception as e:
        logging.error(f"获取电影详情失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500


# 获取用户列表（管理员专属）
@app.route('/api/users', methods=['GET'])
@jwt_required()
def get_users():
    """获取所有用户列表 - 仅管理员可访问"""
    try:
        current_user = get_current_user_dict()
        if current_user.get('role') != 'admin':
            return jsonify({"success": False, "message": "权限不足"}), 403
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, username, role, created_at
            FROM users ORDER BY id
        """)
        
        users = []
        for row in cursor.fetchall():
            user = dict(row)
            if user.get('created_at'):
                user['created_at'] = user['created_at'].isoformat()
            users.append(user)
        
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "users": users}), 200
    except Exception as e:
        logging.error(f"获取用户列表失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500


# 获取用户评论历史
@app.route('/api/users/<int:user_id>/comments', methods=['GET'])
@jwt_required()
def get_user_comments(user_id):
    """获取指定用户的评论历史"""
    try:
        current_user = get_current_user_dict()
        # 只允许用户查看自己的评论，或管理员查看任何人的评论
        if current_user.get('id') != user_id and current_user.get('role') != 'admin':
            return jsonify({"success": False, "message": "权限不足"}), 403
        
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        per_page = min(per_page, 100)
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        # 获取用户评论总数
        cursor.execute("SELECT COUNT(*) as count FROM comments WHERE user_id = %s", (user_id,))
        result = cursor.fetchone()
        total = result['count'] if isinstance(result, dict) else result[0]
        
        # 获取用户评论列表
        cursor.execute("""
            SELECT c.id, c.content, c.sentiment, c.timestamp, c.movie_id, m.title as movie_title
            FROM comments c
            JOIN movies m ON c.movie_id = m.id
            WHERE c.user_id = %s
            ORDER BY c.timestamp DESC
            LIMIT %s OFFSET %s
        """, (user_id, per_page, (page - 1) * per_page))
        
        comments = []
        for row in cursor.fetchall():
            comment = dict(row)
            if comment.get('timestamp'):
                comment['timestamp'] = comment['timestamp'].isoformat() if hasattr(comment['timestamp'], 'isoformat') else str(comment['timestamp'])
            comments.append(comment)
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "comments": comments,
            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total,
                "pages": (total + per_page - 1) // per_page if total > 0 else 0
            }
        }), 200
    except Exception as e:
        logging.error(f"获取用户评论历史失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500


# 删除评论（管理员专属）
@app.route('/api/comments/<int:comment_id>', methods=['DELETE'])
@jwt_required()
def delete_comment(comment_id):
    """删除指定评论 - 仅管理员可访问"""
    try:
        current_user = get_current_user_dict()
        if current_user.get('role') != 'admin':
            return jsonify({"success": False, "message": "权限不足"}), 403
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        # 检查评论是否存在
        cursor.execute("SELECT id FROM comments WHERE id = %s", (comment_id,))
        if not cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "评论不存在"}), 404
        
        # 删除评论
        cursor.execute("DELETE FROM comments WHERE id = %s", (comment_id,))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "message": "评论已删除"}), 200
    except Exception as e:
        logging.error(f"删除评论失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500


# 导出评论CSV（管理员专属）
@app.route('/api/export/comments', methods=['GET'])
@jwt_required()
def export_comments():
    """导出评论数据为CSV - 仅管理员可访问"""
    try:
        current_user = get_current_user_dict()
        if current_user.get('role') != 'admin':
            return jsonify({"success": False, "message": "权限不足"}), 403
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT c.id, c.content, c.sentiment, c.confidence, c.analysis_method,
                   c.timestamp, u.username, m.title as movie_title
            FROM comments c
            JOIN users u ON c.user_id = u.id
            JOIN movies m ON c.movie_id = m.id
            ORDER BY c.timestamp DESC
        """)
        
        comments = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        # 生成CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # 写入表头
        header = ['id', 'content', 'sentiment', 'confidence', 'analysis_method', 
                  'timestamp', 'username', 'movie_title']
        writer.writerow(header)
        
        # 写入数据
        for comment in comments:
            row = dict(comment)
            timestamp = row.get('timestamp', '')
            if hasattr(timestamp, 'isoformat'):
                timestamp = timestamp.isoformat()
            
            writer.writerow([
                row.get('id', ''),
                row.get('content', ''),
                row.get('sentiment', ''),
                row.get('confidence', ''),
                row.get('analysis_method', ''),
                timestamp,
                row.get('username', ''),
                row.get('movie_title', '')
            ])
        
        csv_content = output.getvalue()
        output.close()
        
        return Response(
            csv_content,
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=comments_export.csv'}
        )
    except Exception as e:
        logging.error(f"导出评论失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500


# 导出统计数据CSV（管理员专属）
@app.route('/api/export/statistics', methods=['GET'])
@jwt_required()
def export_statistics():
    """导出统计数据为CSV - 仅管理员可访问"""
    try:
        current_user = get_current_user_dict()
        if current_user.get('role') != 'admin':
            return jsonify({"success": False, "message": "权限不足"}), 403
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        # 获取每部电影的情感统计
        cursor.execute("""
            SELECT m.id, m.title, 
                   SUM(CASE WHEN c.sentiment = 'positive' THEN 1 ELSE 0 END) as positive_count,
                   SUM(CASE WHEN c.sentiment = 'neutral' THEN 1 ELSE 0 END) as neutral_count,
                   SUM(CASE WHEN c.sentiment = 'negative' THEN 1 ELSE 0 END) as negative_count,
                   COUNT(c.id) as total_count
            FROM movies m
            LEFT JOIN comments c ON m.id = c.movie_id
            GROUP BY m.id, m.title
            ORDER BY m.id
        """)
        
        stats = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        # 生成CSV
        output = io.StringIO()
        writer = csv.writer(output)
        
        # 写入表头
        header = ['movie_id', 'movie_title', 'positive_count', 'neutral_count', 
                  'negative_count', 'total_count']
        writer.writerow(header)
        
        # 写入数据
        for stat in stats:
            row = dict(stat)
            writer.writerow([
                row.get('id', ''),
                row.get('title', ''),
                row.get('positive_count', 0),
                row.get('neutral_count', 0),
                row.get('negative_count', 0),
                row.get('total_count', 0)
            ])
        
        csv_content = output.getvalue()
        output.close()
        
        return Response(
            csv_content,
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=statistics_export.csv'}
        )
    except Exception as e:
        logging.error(f"导出统计数据失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500


# 情感趋势API
@app.route('/api/sentiment/trend', methods=['GET'])
def get_sentiment_trend():
    """获取情感趋势数据"""
    try:
        days = int(request.args.get('days', 7))
        movie_id = request.args.get('movie_id')
        
        # 限制天数范围
        days = max(1, min(days, 365))
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        # 构建查询
        if movie_id:
            query = """
                SELECT DATE(timestamp) as date,
                       SUM(CASE WHEN sentiment = 'positive' THEN 1 ELSE 0 END) as positive,
                       SUM(CASE WHEN sentiment = 'neutral' THEN 1 ELSE 0 END) as neutral,
                       SUM(CASE WHEN sentiment = 'negative' THEN 1 ELSE 0 END) as negative,
                       COUNT(*) as total
                FROM comments
                WHERE movie_id = %s AND timestamp >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
                GROUP BY DATE(timestamp)
                ORDER BY date
            """
            cursor.execute(query, (movie_id, days))
        else:
            query = """
                SELECT DATE(timestamp) as date,
                       SUM(CASE WHEN sentiment = 'positive' THEN 1 ELSE 0 END) as positive,
                       SUM(CASE WHEN sentiment = 'neutral' THEN 1 ELSE 0 END) as neutral,
                       SUM(CASE WHEN sentiment = 'negative' THEN 1 ELSE 0 END) as negative,
                       COUNT(*) as total
                FROM comments
                WHERE timestamp >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
                GROUP BY DATE(timestamp)
                ORDER BY date
            """
            cursor.execute(query, (days,))
        
        rows = cursor.fetchall()
        
        # 生成完整的日期范围数据
        trend = []
        today = datetime.date.today()
        
        # 创建日期到数据的映射
        date_data = {}
        for row in rows:
            date_str = row['date'].isoformat() if hasattr(row['date'], 'isoformat') else str(row['date'])
            date_data[date_str] = {
                'date': date_str,
                'positive': row['positive'] or 0,
                'neutral': row['neutral'] or 0,
                'negative': row['negative'] or 0,
                'total': row['total'] or 0
            }
        
        # 填充所有日期
        for i in range(days - 1, -1, -1):
            date = today - datetime.timedelta(days=i)
            date_str = date.isoformat()
            if date_str in date_data:
                trend.append(date_data[date_str])
            else:
                trend.append({
                    'date': date_str,
                    'positive': 0,
                    'neutral': 0,
                    'negative': 0,
                    'total': 0
                })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "trend": trend,
            "days": days,
            "movie_id": movie_id
        }), 200
        
    except Exception as e:
        logging.error(f"获取情感趋势失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500


# 模型状态API
@app.route('/api/model/status', methods=['GET'])
def get_model_status():
    """获取情感分析模型状态"""
    try:
        status = bert_analyzer.get_status()
        return jsonify({
            "success": True,
            "loaded": status.get('loaded', False),
            "loading": status.get('loading', False),
            "error": status.get('error'),
            "attempts": status.get('attempts', 0),
            "last_attempt_time": status.get('last_attempt_time'),
            "model_name": status.get('model_name', 'bert-base-chinese'),
            "speed": status.get('speed', '约 0.5 秒/条')
        }), 200
    except Exception as e:
        logging.error(f"获取模型状态失败: {str(e)}")
        return jsonify({
            "success": False,
            "message": "获取模型状态失败",
            "loaded": False,
            "loading": False,
            "error": str(e)
        }), 500


# 重新加载模型API
@app.route('/api/model/reload', methods=['POST'])
@jwt_required()
def reload_model():
    """重新加载情感分析模型"""
    try:
        current_user = get_current_user_dict()
        if current_user.get('role') != 'admin':
            return jsonify({"success": False, "message": "权限不足"}), 403
        
        # 尝试重新加载模型
        bert_analyzer.reload()
        status = bert_analyzer.get_status()
        
        return jsonify({
            "success": True,
            "message": "模型重新加载请求已提交",
            "status": status
        }), 200
    except Exception as e:
        logging.error(f"重新加载模型失败: {str(e)}")
        return jsonify({"success": False, "message": f"重新加载失败: {str(e)}"}), 500


# 测试模型API
@app.route('/api/model/test', methods=['POST'])
@jwt_required()
def test_model():
    """测试情感分析模型"""
    try:
        current_user = get_current_user_dict()
        if current_user.get('role') != 'admin':
            return jsonify({"success": False, "message": "权限不足"}), 403
        
        data = request.get_json() or {}
        test_text = data.get('text', '这部电影非常精彩，强烈推荐！')
        
        result = bert_analyzer.analyze(test_text)
        
        return jsonify({
            "success": True,
            "test_text": test_text,
            "result": result
        }), 200
    except Exception as e:
        logging.error(f"测试模型失败: {str(e)}")
        return jsonify({"success": False, "message": f"测试失败: {str(e)}"}), 500


# 导出用户数据API
@app.route('/api/export-user-data', methods=['GET'])
@jwt_required()
def export_user_data():
    """导出当前用户的所有数据"""
    try:
        current_user = get_current_user_dict()
        user_id = current_user.get('id')
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        # 获取用户信息
        cursor.execute("SELECT id, username, role, created_at FROM users WHERE id = %s", (user_id,))
        user_info = cursor.fetchone()
        if user_info:
            user_info = dict(user_info)
            if user_info.get('created_at'):
                user_info['created_at'] = user_info['created_at'].isoformat() if hasattr(user_info['created_at'], 'isoformat') else str(user_info['created_at'])
        
        # 获取用户评论
        cursor.execute("""
            SELECT c.id, c.content, c.sentiment, c.timestamp, m.title as movie_title
            FROM comments c
            JOIN movies m ON c.movie_id = m.id
            WHERE c.user_id = %s
            ORDER BY c.timestamp DESC
        """, (user_id,))
        
        comments = []
        for row in cursor.fetchall():
            comment = dict(row)
            if comment.get('timestamp'):
                comment['timestamp'] = comment['timestamp'].isoformat() if hasattr(comment['timestamp'], 'isoformat') else str(comment['timestamp'])
            comments.append(comment)
        
        cursor.close()
        conn.close()
        
        # 构建导出数据
        export_data = {
            "user_info": user_info,
            "comments": comments,
            "export_time": datetime.datetime.now().isoformat(),
            "total_comments": len(comments)
        }
        
        # 返回JSON文件
        response = Response(
            json.dumps(export_data, ensure_ascii=False, indent=2),
            mimetype='application/json',
            headers={
                'Content-Disposition': f'attachment; filename={current_user.get("username", "user")}_data.json'
            }
        )
        return response
        
    except Exception as e:
        logging.error(f"导出用户数据失败: {str(e)}")
        return jsonify({"success": False, "message": "导出失败"}), 500


# 推荐电影API - 基于正面评价比例推荐
@app.route('/api/movies/recommended', methods=['GET'])
def get_recommended_movies():
    """获取推荐电影 - 基于正面评价比例排序"""
    try:
        limit = int(request.args.get('limit', 10))
        limit = max(1, min(limit, 50))
        
        conn = get_db_connection()
        if not conn:
            return jsonify({"success": False, "message": "数据库连接失败"}), 500
            
        cursor = conn.cursor()
        
        # 获取有评论的电影，按正面评价比例排序
        cursor.execute("""
            SELECT m.id, m.title, m.description, m.poster_url, m.release_date,
                   COUNT(c.id) as total_comments,
                   SUM(CASE WHEN c.sentiment = 'positive' THEN 1 ELSE 0 END) as positive_count,
                   SUM(CASE WHEN c.sentiment = 'positive' THEN 1 ELSE 0 END) / COUNT(c.id) as positive_ratio
            FROM movies m
            JOIN comments c ON m.id = c.movie_id
            GROUP BY m.id, m.title, m.description, m.poster_url, m.release_date
            HAVING COUNT(c.id) >= 3
            ORDER BY positive_ratio DESC, total_comments DESC
            LIMIT %s
        """, (limit,))
        
        movies = []
        for row in cursor.fetchall():
            movie = dict(row)
            movie['release_date'] = movie['release_date'].isoformat() if movie.get('release_date') else ''
            movie['positive_ratio'] = float(movie.get('positive_ratio', 0))
            movies.append(movie)
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "movies": movies,
            "recommendation_criteria": "基于正面评价比例排序，优先推荐好评率高且评论数量充足的电影"
        }), 200
        
    except Exception as e:
        logging.error(f"获取推荐电影失败: {str(e)}")
        return jsonify({"success": False, "message": "服务器错误"}), 500


# 静态文件服务
@app.route('/')
def serve_index():
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/<path:path>')
def serve_static(path):
    if os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, 'index.html')


if __name__ == '__main__':
    init_database()
    app.run(host='0.0.0.0', port=5000, debug=True)
