import bcrypt
import os
import psycopg2

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
if len(ADMIN_PASSWORD) < 12:
    raise SystemExit("ADMIN_PASSWORD must be at least 12 characters")

db_url = os.getenv("DATABASE_URL", "postgresql://ai_report_user:password@db:5432/ai_report")

try:
    conn = psycopg2.connect(db_url)
    cursor = conn.cursor()
    hashed_pwd = bcrypt.hashpw(
        ADMIN_PASSWORD.encode("utf-8")[:72], bcrypt.gensalt()
    ).decode("utf-8")

    cursor.execute(
        "UPDATE users SET password = %s WHERE username = %s",
        (hashed_pwd, "admin"),
    )
    conn.commit()

    cursor.execute("SELECT 1 FROM users WHERE username = %s", ("admin",))
    if cursor.fetchone():
        print("Admin password updated.")
    else:
        cursor.execute(
            "INSERT INTO users (username, password, email, role) "
            "VALUES (%s, %s, %s, %s)",
            ("admin", hashed_pwd, "admin@example.com", "super_admin"),
        )
        conn.commit()
        print("Admin user created.")

    cursor.close()
    conn.close()
except Exception as exc:
    print(f"Error: {exc}")
    raise
