import psycopg2
import os
from dotenv import load_dotenv
load_dotenv()

DATABASES_TO_RESET = [
    'cart-service',
    'order-service',
    'comment-rate-service',
    'recommender-ai-service',
]

try:
    conn = psycopg2.connect(dbname='postgres', user='postgres', password=os.environ.get('DB_PASSWORD', ''), host='localhost')
    conn.autocommit = True
    cur = conn.cursor()
    
    for db_name in DATABASES_TO_RESET:
        try:
            # Terminate existing connections
            cur.execute(f"""
                SELECT pg_terminate_backend(pg_stat_activity.pid)
                FROM pg_stat_activity
                WHERE pg_stat_activity.datname = '{db_name}'
                AND pid <> pg_backend_pid();
            """)
            cur.execute(f'DROP DATABASE IF EXISTS "{db_name}"')
            cur.execute(f'CREATE DATABASE "{db_name}"')
            print(f'[OK] Reset database: {db_name}')
        except Exception as e:
            print(f'[ERR] {db_name}: {e}')
    
    conn.close()
    print('Done! All databases reset.')
except Exception as e:
    print(f'Error: {e}')
