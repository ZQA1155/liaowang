import sqlite3
import datetime

# 连接到SQLite数据库
conn = sqlite3.connect('lookout_system.db')
cursor = conn.cursor()

# 创建用户表
cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL
)
''')

# 创建搜索结果表
cursor.execute('''
CREATE TABLE IF NOT EXISTS search_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    keyword TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    summary TEXT,
    cover_url TEXT,
    created_at TIMESTAMP NOT NULL
)
''')

# 创建报告表
cursor.execute('''
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    pdf_path TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL
)
''')

# 创建收藏表
cursor.execute('''
CREATE TABLE IF NOT EXISTS favorites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    result_id INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (result_id) REFERENCES search_results(id),
    UNIQUE(user_id, result_id)
)
''')

# 插入默认管理员用户
admin_username = 'admin'
admin_password = 'admin888'
admin_role = 'admin'
admin_created_at = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

try:
    cursor.execute('''
    INSERT INTO users (username, password, role, created_at)
    VALUES (?, ?, ?, ?)
    ''', (admin_username, admin_password, admin_role, admin_created_at))
    print("默认管理员用户已创建")
except sqlite3.IntegrityError:
    print("默认管理员用户已存在")

# 提交事务并关闭连接
conn.commit()
conn.close()

print("数据库初始化完成！")