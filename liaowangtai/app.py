from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file
import sqlite3
import datetime
import os
from fpdf import FPDF
from baidu_spider import baidu_search

app = Flask(__name__)
app.secret_key = 'lookout_system_secret_key'

# 数据库连接函数
def get_db_connection():
    conn = sqlite3.connect('lookout_system.db')
    conn.row_factory = sqlite3.Row
    return conn

# 登录页面
@app.route('/')
def index():
    return render_template('login.html')

# 注册页面
@app.route('/register')
def register():
    return render_template('register.html')

# 注册验证
@app.route('/register', methods=['POST'])
def register_user():
    username = request.form['username']
    password = request.form['password']
    confirm_password = request.form['confirm_password']
    
    # 验证密码是否一致
    if password != confirm_password:
        return render_template('register.html', error='两次输入的密码不一致')
    
    try:
        # 获取数据库连接
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 检查用户名是否已存在
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        existing_user = cursor.fetchone()
        
        if existing_user:
            conn.close()
            return render_template('register.html', error='用户名已存在')
        
        # 插入新用户
        created_at = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('''
        INSERT INTO users (username, password, role, created_at)
        VALUES (?, ?, ?, ?)
        ''', (username, password, 'user', created_at))
        conn.commit()
        conn.close()
        
        # 注册成功后重定向到登录页面
        return redirect(url_for('index'))
        
    except Exception as e:
        print(f"注册错误: {e}")
        return render_template('register.html', error='注册失败，请稍后重试')

# 登录验证
@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
    conn.close()
    
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        return redirect(url_for('dashboard'))
    else:
        return render_template('login.html', error='用户名或密码错误')

# 登出
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

# 后台主页
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    return render_template('dashboard.html')

# 搜索功能
@app.route('/search', methods=['POST'])
def search():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    keyword = request.form['keyword']
    results = baidu_search(keyword)
    
    return jsonify({'results': results})

# 保存搜索结果
@app.route('/save_results', methods=['POST'])
def save_results():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    results = request.get_json()['results']
    keyword = request.get_json()['keyword']
    
    conn = get_db_connection()
    created_at = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    for result in results:
        conn.execute('''
        INSERT INTO search_results (keyword, title, url, summary, cover_url, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', (keyword, result['title'], result['url'], result['summary'], result['cover_url'], created_at))
    
    conn.commit()
    conn.close()
    
    return jsonify({'message': '保存成功！'})

# 数据仓库页面
@app.route('/data_warehouse')
def data_warehouse():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    conn = get_db_connection()
    
    # 获取所有搜索关键词用于筛选
    keywords = conn.execute('SELECT DISTINCT keyword FROM search_results ORDER BY keyword').fetchall()
    
    # 获取所有结果
    results = conn.execute('SELECT * FROM search_results ORDER BY created_at DESC').fetchall()
    
    conn.close()
    
    return render_template('data_warehouse.html', results=results, keywords=keywords)

# 按关键词筛选结果
@app.route('/filter_by_keyword', methods=['POST'])
def filter_by_keyword():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    keyword = request.form['keyword']
    
    conn = get_db_connection()
    
    if keyword:
        results = conn.execute('SELECT * FROM search_results WHERE keyword = ? ORDER BY created_at DESC', (keyword,)).fetchall()
    else:
        results = conn.execute('SELECT * FROM search_results ORDER BY created_at DESC').fetchall()
    
    # 获取所有搜索关键词用于筛选
    keywords = conn.execute('SELECT DISTINCT keyword FROM search_results ORDER BY keyword').fetchall()
    
    conn.close()
    
    return render_template('data_warehouse.html', results=results, keywords=keywords)

# 生成PDF报告
@app.route('/generate_pdf', methods=['POST'])
def generate_pdf():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    result_ids = request.form.getlist('result_ids')
    
    conn = get_db_connection()
    results = conn.execute('SELECT * FROM search_results WHERE id IN ({})'.format(','.join('?' for _ in result_ids)), result_ids).fetchall()
    conn.close()
    
    # 创建PDF
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    
    # 设置标题
    pdf.set_font("Arial", size=16, style='B')
    pdf.cell(200, 10, txt="智能瞭望数据分析报告", ln=1, align='C')
    pdf.ln(10)
    
    # 添加报告内容
    for i, result in enumerate(results, 1):
        # 设置粗体字体显示标题
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(200, 10, txt=f"{i}. {result['title']}", ln=1)
        # 恢复正常字体
        pdf.set_font("Arial", '', 12)
        pdf.cell(200, 10, txt=f"URL: {result['url']}", ln=1)
        if result['summary']:
            pdf.multi_cell(200, 10, txt=f"概要: {result['summary']}")
        pdf.ln(5)
    
    # 保存PDF
    pdf_path = f"reports/report_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
    os.makedirs('reports', exist_ok=True)
    pdf.output(pdf_path)
    
    # 保存报告信息到数据库
    conn = get_db_connection()
    conn.execute('''
    INSERT INTO reports (title, content, pdf_path, created_at)
    VALUES (?, ?, ?, ?)
    ''', (f"搜索结果报告 - {datetime.datetime.now().strftime('%Y-%m-%d')}", f"包含 {len(results)} 个搜索结果", pdf_path, datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    conn.close()
    
    return jsonify({'pdf_path': pdf_path})

# 下载PDF报告
@app.route('/download_pdf/<path:pdf_path>')
def download_pdf(pdf_path):
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    return send_file(pdf_path, as_attachment=True)

# 添加收藏
@app.route('/add_favorite/<int:result_id>', methods=['POST'])
def add_favorite(result_id):
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        created_at = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        conn.execute('''
        INSERT OR IGNORE INTO favorites (user_id, result_id, created_at)
        VALUES (?, ?, ?)
        ''', (user_id, result_id, created_at))
        conn.commit()
        conn.close()
        
        return jsonify({'message': '收藏成功！'})
    except Exception as e:
        print(f"添加收藏错误: {e}")
        return jsonify({'message': '收藏失败，请稍后重试'}), 500

# 取消收藏
@app.route('/remove_favorite/<int:result_id>', methods=['POST'])
def remove_favorite(result_id):
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        conn.execute('''
        DELETE FROM favorites WHERE user_id = ? AND result_id = ?
        ''', (user_id, result_id))
        conn.commit()
        conn.close()
        
        return jsonify({'message': '取消收藏成功！'})
    except Exception as e:
        print(f"取消收藏错误: {e}")
        return jsonify({'message': '取消收藏失败，请稍后重试'}), 500

# 获取用户收藏列表
@app.route('/favorites')
def favorites():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    user_id = session['user_id']
    
    try:
        conn = get_db_connection()
        favorites = conn.execute('''
        SELECT search_results.* FROM search_results
        JOIN favorites ON search_results.id = favorites.result_id
        WHERE favorites.user_id = ?
        ORDER BY favorites.created_at DESC
        ''', (user_id,)).fetchall()
        conn.close()
        
        return render_template('favorites.html', favorites=favorites)
    except Exception as e:
        print(f"获取收藏列表错误: {e}")
        return render_template('favorites.html', favorites=[])

if __name__ == '__main__':
    app.run(debug=True)