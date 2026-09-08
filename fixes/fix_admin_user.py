import bcrypt
import psycopg2
import os

# 获取数据库连接信息
db_url = os.getenv('DATABASE_URL', 'postgresql://ai_report_user:password@db:5432/ai_report')

try:
    # 连接数据库
    conn = psycopg2.connect(db_url)
    cursor = conn.cursor()
    
    # 检查admin用户的详细信息
    cursor.execute(
        'SELECT id, username, password, email, role, is_active FROM users WHERE username = %s',
        ('admin',)
    )
    user = cursor.fetchone()
    
    if user:
        user_id, username, password, email, role, is_active = user
        print(f'Admin user found:')
        print(f'  ID: {user_id}')
        print(f'  Username: {username}')
        print(f'  Email: {email}')
        print(f'  Role: {role}')
        print(f'  Is active: {is_active}')
        print(f'  Password hash starts with: {password[:20]}...')
        
        # 验证当前密码是否为admin123
        is_valid = bcrypt.checkpw('admin123'.encode('utf-8'), password.encode('utf-8'))
        print(f'  Current password is admin123: {is_valid}')
        
        # 如果密码不正确或用户未激活，进行修复
        if not is_valid or not is_active:
            print('\nFixing admin user...')
            
            # 生成新的密码哈希值
            new_password = 'admin123'
            hashed_pwd = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
            
            # 更新用户信息
            update_query = '''
                UPDATE users 
                SET password = %s, is_active = true 
                WHERE username = %s
            '''
            cursor.execute(update_query, (hashed_pwd, 'admin'))
            conn.commit()
            
            print('Admin user fixed successfully!')
            print('  New password: admin123')
            print('  User activated: true')
        else:
            print('\nAdmin user is already in good condition!')
            print('  Password: admin123')
            print('  User is active: true')
    else:
        print('Admin user not found, creating new one...')
        
        # 创建新的admin用户
        new_password = 'admin123'
        hashed_pwd = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        create_query = '''
            INSERT INTO users (username, password, email, role, is_active)
            VALUES (%s, %s, %s, %s, true)
        '''
        cursor.execute(create_query, ('admin', hashed_pwd, 'admin@example.com', 'super_admin'))
        conn.commit()
        
        print('Admin user created successfully!')
        print('  Username: admin')
        print('  Password: admin123')
        print('  Role: super_admin')
        print('  User activated: true')
    
    # 关闭游标和连接
    cursor.close()
    conn.close()
    
except Exception as e:
    print(f'Error: {e}')
