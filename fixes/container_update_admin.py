import bcrypt
import psycopg2
import os

# 获取数据库连接信息
db_url = os.getenv('DATABASE_URL', 'postgresql://ai_report_user:password@db:5432/ai_report')

try:
    # 连接数据库
    conn = psycopg2.connect(db_url)
    cursor = conn.cursor()
    
    # 生成新的密码哈希值
    new_password = 'admin123'
    hashed_pwd = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    # 更新admin用户的密码
    cursor.execute('UPDATE users SET password = %s WHERE username = %s', (hashed_pwd, 'admin'))
    conn.commit()
    
    # 检查admin用户是否存在
    cursor.execute('SELECT 1 FROM users WHERE username = %s', ('admin',))
    result = cursor.fetchone()
    
    if result:
        print('Admin user exists:', result is not None)
        print('Admin password updated to admin123 successfully!')
    else:
        print('Admin user not found, creating...')
        # 如果admin用户不存在，创建一个
        hashed_pwd = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        cursor.execute(
            'INSERT INTO users (username, password, email, role) VALUES (%s, %s, %s, %s)',
            ('admin', hashed_pwd, 'admin@example.com', 'super_admin')
        )
        conn.commit()
        print('Admin user created with password admin123!')
    
    # 关闭游标和连接
    cursor.close()
    conn.close()
    
except Exception as e:
    print(f'Error: {e}')
