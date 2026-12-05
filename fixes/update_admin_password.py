import os

import bcrypt
import psycopg2

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
if len(ADMIN_PASSWORD) < 12:
    raise SystemExit("ADMIN_PASSWORD must be at least 12 characters")

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://ai_report_user:password@localhost:5433/ai_report",
)


def update_admin_password():
    try:
        hashed_password = bcrypt.hashpw(
            ADMIN_PASSWORD.encode("utf-8")[:72], bcrypt.gensalt()
        ).decode("utf-8")

        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET password = %s WHERE username = 'admin'",
            (hashed_password,),
        )
        conn.commit()

        cursor.execute("SELECT 1 FROM users WHERE username = 'admin'")
        if cursor.fetchone():
            print("超级管理员密码更新成功。")
        else:
            print("超级管理员密码更新失败：用户不存在。")

        cursor.close()
        conn.close()
    except Exception as exc:
        print(f"更新密码时出错: {exc}")
        raise


if __name__ == "__main__":
    update_admin_password()
