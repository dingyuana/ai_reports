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
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA synchronous=NORMAL")
        
        # 创建用户表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                email TEXT,
                role TEXT NOT NULL DEFAULT 'teacher',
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
                user_agent TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        cursor.execute("UPDATE users SET role = 'teacher' WHERE role = 'user'")

        # 兼容旧库：logs 表可能没有 user_agent 列
        cursor.execute("PRAGMA table_info(logs)")
        log_columns = {row[1] for row in cursor.fetchall()}
        if "user_agent" not in log_columns:
            cursor.execute("ALTER TABLE logs ADD COLUMN user_agent TEXT")

        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_logs_created_at ON logs (created_at)"
        )
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_logs_user_id ON logs (user_id)")
        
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
        
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_templates_user_id ON templates (user_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_user_configs_user_id ON user_configs (user_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_grading_criteria_user_id ON grading_criteria (user_id)"
        )

        # 检查是否存在管理员账户
        cursor.execute("SELECT 1 FROM users WHERE username = 'admin'")
        admin_exists = cursor.fetchone()
        
        if not admin_exists:
            # 禁止创建已知默认口令；首次部署必须显式提供 ADMIN_PASSWORD
            import bcrypt
            password = os.getenv("ADMIN_PASSWORD", "")
            if len(password) < 12:
                raise RuntimeError(
                    "首次初始化需要设置 ADMIN_PASSWORD（至少 12 位），"
                    "已拒绝创建默认管理员账户"
                )
            hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            cursor.execute(
                "INSERT INTO users (username, password, email, role) VALUES (?, ?, ?, ?)",
                ('admin', hashed_password, 'admin@example.com', 'super_admin')
            )
            print("管理员账户创建成功")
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
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("PRAGMA foreign_keys=ON")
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
