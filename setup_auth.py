"""
Setup script: Creates the auth-service database and a default manager user.
Run this BEFORE `docker compose up --build` if auth-service database doesn't exist.

Usage:
    python setup_auth.py
"""
import psycopg2
from psycopg2 import sql
import hashlib, os
from dotenv import load_dotenv
load_dotenv()

PG_HOST = 'localhost'
PG_PORT = 5432
PG_USER = 'postgres'
PG_PASSWORD = os.environ.get('DB_PASSWORD', '')

DATABASES_TO_CREATE = ['auth-service', 'api-gateway']

def create_databases():
    """Create any missing PostgreSQL databases."""
    conn = psycopg2.connect(
        host=PG_HOST, port=PG_PORT,
        user=PG_USER, password=PG_PASSWORD,
        dbname='postgres'
    )
    conn.autocommit = True
    cur = conn.cursor()

    for db_name in DATABASES_TO_CREATE:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
        if not cur.fetchone():
            cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(db_name)))
            print(f"✅ Created database: {db_name}")
        else:
            print(f"⏭️  Database already exists: {db_name}")

    cur.close()
    conn.close()


def create_manager_user():
    """Create a default manager user in the auth-service database."""
    try:
        conn = psycopg2.connect(
            host=PG_HOST, port=PG_PORT,
            user=PG_USER, password=PG_PASSWORD,
            dbname='auth-service'
        )
        conn.autocommit = True
        cur = conn.cursor()

        # Check if api_user table exists
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'api_user'
            )
        """)
        if not cur.fetchone()[0]:
            print("⚠️  Table api_user doesn't exist yet. Run 'docker compose up --build' first, then run this script again.")
            cur.close()
            conn.close()
            return

        # Check if manager already exists
        cur.execute("SELECT id FROM api_user WHERE email = 'admin@bookstore.com'")
        if cur.fetchone():
            print("⏭️  Manager user already exists")
            cur.close()
            conn.close()
            return

        # Create manager user
        salt = os.urandom(32).hex()
        password_hash = hashlib.sha256((salt + 'admin123').encode()).hexdigest()

        cur.execute("""
            INSERT INTO api_user (email, password_hash, salt, name, role, phone, address, is_active, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
        """, ('admin@bookstore.com', password_hash, salt, 'Admin Manager', 'manager', '', '', True))

        print("✅ Created manager user: admin@bookstore.com / admin123")

        cur.close()
        conn.close()
    except Exception as e:
        print(f"⚠️  Could not create manager user: {e}")
        print("   This is normal if auth-service hasn't run migrations yet.")
        print("   Run 'docker compose up --build' first, then run this script again.")


if __name__ == '__main__':
    print("=" * 50)
    print("BookStore Auth Setup")
    print("=" * 50)
    print()
    print("1. Creating databases...")
    create_databases()
    print()
    print("2. Creating manager user...")
    create_manager_user()
    print()
    print("Done! You can now run: docker compose up --build")
