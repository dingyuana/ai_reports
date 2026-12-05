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
    cursor.execute(
        "SELECT id, username, password, email, role, is_active "
        "FROM users WHERE username = %s",
        ("admin",),
    )
    user = cursor.fetchone()

    if user:
        user_id, username, password, email, role, is_active = user
        print("Admin user found:")
        print(f"  ID: {user_id}")
        print(f"  Username: {username}")
        print(f"  Email: {email}")
        print(f"  Role: {role}")
        print(f"  Is active: {is_active}")

        is_valid = bcrypt.checkpw(
            ADMIN_PASSWORD.encode("utf-8")[:72], password.encode("utf-8")
        )
        print(f"  Current password matches ADMIN_PASSWORD: {is_valid}")

        if not is_valid or not is_active:
            hashed_pwd = bcrypt.hashpw(
                ADMIN_PASSWORD.encode("utf-8")[:72], bcrypt.gensalt()
            ).decode("utf-8")
            cursor.execute(
                "UPDATE users SET password = %s, is_active = true "
                "WHERE username = %s",
                (hashed_pwd, "admin"),
            )
            conn.commit()
            print("Admin user fixed.")
        else:
            print("Admin user is already in good condition.")
    else:
        hashed_pwd = bcrypt.hashpw(
            ADMIN_PASSWORD.encode("utf-8")[:72], bcrypt.gensalt()
        ).decode("utf-8")
        cursor.execute(
            "INSERT INTO users (username, password, email, role, is_active) "
            "VALUES (%s, %s, %s, %s, true)",
            ("admin", hashed_pwd, "admin@example.com", "super_admin"),
        )
        conn.commit()
        print("Admin user created.")

    cursor.close()
    conn.close()
except Exception as exc:
    print(f"Error: {exc}")
    raise
