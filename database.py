import os
import sqlite3
from contextlib import contextmanager

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///users.db"
)

connection_pool = None

def init_db_pool():
    global connection_pool
    try:
        # SQLite 使用文件路径而不是连接池
        db_path = DATABASE_URL.replace("sqlite:///", "")
        if not os.path.exists(db_path):
            print(f"SQLite数据库文件不存在，将创建新数据库: {db_path}")
        
        # 测试连接
        conn = sqlite3.connect(db_path)
        conn.close()
        print("SQLite数据库连接初始化成功")
    except Exception as e:
        print(f"数据库连接初始化失败: {e}")
        raise

def init_database():
    """初始化数据库表结构"""
    db_path = DATABASE_URL.replace("sqlite:///", "")
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 创建用户表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                email TEXT,
                role TEXT NOT NULL DEFAULT 'user',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                last_login TEXT
            )
        ''')
        
        # 创建日志表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                details TEXT,
                ip_address TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # 创建模板表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                name TEXT NOT NULL,
                content TEXT NOT NULL,
                min_score INTEGER DEFAULT 60,
                max_score INTEGER DEFAULT 95,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # 创建用户配置表（保存单个用户的当前配置）
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                criteria TEXT NOT NULL,
                min_score INTEGER DEFAULT 60,
                max_score INTEGER DEFAULT 95,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE (user_id)
            )
        ''')
        
        # 创建批阅标准表（支持多个标准）
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS grading_criteria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                criteria TEXT NOT NULL,
                min_score INTEGER DEFAULT 60,
                max_score INTEGER DEFAULT 95,
                is_active INTEGER DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # 检查是否存在管理员账户
        cursor.execute("SELECT 1 FROM users WHERE username = 'admin'")
        admin_exists = cursor.fetchone()
        
        if not admin_exists:
            # 创建默认管理员账户 (密码: admin123)
            import bcrypt
            password = 'admin123'
            hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            cursor.execute(
                "INSERT INTO users (username, password, email, role) VALUES (?, ?, ?, ?)",
                ('admin', hashed_password, 'admin@example.com', 'super_admin')
            )
            print("默认管理员账户创建成功")
        else:
            print("默认管理员账户已存在")
        
        conn.commit()
        conn.close()
        print("数据库表结构初始化成功")
        
    except Exception as e:
        print(f"数据库表结构初始化失败: {e}")
        raise

@contextmanager
def get_db_connection():
    db_path = DATABASE_URL.replace("sqlite:///", "")
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        yield conn
    except Exception as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        if conn:
            conn.close()

@contextmanager
def get_db_cursor():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            yield cursor
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()

def close_db_pool():
    print("SQLite数据库连接已关闭")
