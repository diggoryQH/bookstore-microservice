import psycopg2
import os
from dotenv import load_dotenv
load_dotenv()

try:
    conn = psycopg2.connect(dbname='postgres', user='postgres', password=os.environ.get('DB_PASSWORD', ''), host='localhost')
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute('CREATE DATABASE "product-service"')
    print('Database product-service created!')
    conn.close()
except psycopg2.errors.DuplicateDatabase:
    print('Database product-service already exists.')
except Exception as e:
    print(f'Error: {e}')
