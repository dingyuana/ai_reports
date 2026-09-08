import psycopg2
import bcrypt
import os

# 数据库连接信息
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://ai_report_user:password@localhost:5433/ai_report"
)

def update_admin_password():
    """更新admin用户的密码为admin123"""
    try:
        # 生成新的密码哈希值
        new_password = "admin123"
        # 确保密码长度不超过72字节
        password_bytes = new_password.encode('utf-8')[:72]
        hashed_password = bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode('utf-8')
        print(f"生成的密码哈希值: {hashed_password}")
        
        # 连接数据库
        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()
        
        # 更新admin用户的密码
        update_query = "UPDATE users SET password = %s WHERE username = 'admin'"
        cursor.execute(update_query, (hashed_password,))
        
        # 提交更改
        conn.commit()
        
        # 检查是否更新成功
        cursor.execute("SELECT 1 FROM users WHERE username = 'admin'")
        result = cursor.fetchone()
        
        if result:
            print("超级管理员密码更新成功！")
            print("用户名: admin")
            print("新密码: admin123")
        else:
            print("超级管理员密码更新失败！")
        
        # 关闭游标和连接
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"更新密码时出错: {e}")

if __name__ == "__main__":
    update_admin_password()
