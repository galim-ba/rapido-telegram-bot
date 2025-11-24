import sqlite3
import pandas as pd
from datetime import datetime
import pytz

# Московское время
MOSCOW_TZ = pytz.timezone('Europe/Moscow')

def get_moscow_time():
    return datetime.now(MOSCOW_TZ)

def init_db():
    conn = sqlite3.connect('rapido.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS draws (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            draw_number INTEGER UNIQUE NOT NULL,
            draw_date TEXT NOT NULL,
            ball1 INTEGER NOT NULL, ball2 INTEGER NOT NULL, ball3 INTEGER NOT NULL,
            ball4 INTEGER NOT NULL, ball5 INTEGER NOT NULL, ball6 INTEGER NOT NULL,
            ball7 INTEGER NOT NULL, ball8 INTEGER NOT NULL,
            additional_ball INTEGER NOT NULL,
            numbers TEXT NOT NULL,
            additional_number INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER UNIQUE NOT NULL,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    print(f"✅ База данных создана: {get_moscow_time().strftime('%H:%M:%S')}")

def get_draws_count():
    conn = sqlite3.connect('rapido.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM draws")
    count = cursor.fetchone()[0]
    conn.close()
    return count

def save_draw(draw_data):
    conn = sqlite3.connect('rapido.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT OR IGNORE INTO draws (
                draw_number, draw_date, ball1, ball2, ball3, ball4, ball5, ball6, ball7, ball8,
                additional_ball, numbers, additional_number
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            draw_data['draw_number'], draw_data['draw_date'],
            draw_data['ball1'], draw_data['ball2'], draw_data['ball3'],
            draw_data['ball4'], draw_data['ball5'], draw_data['ball6'],
            draw_data['ball7'], draw_data['ball8'],
            draw_data['additional_ball'], draw_data['numbers'],
            draw_data['additional_number']
        ))
        
        conn.commit()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка сохранения: {e}")
        return False
    finally:
        conn.close()

def get_last_draws(limit=10):
    conn = sqlite3.connect('rapido.db')
    query = "SELECT * FROM draws ORDER BY draw_number DESC LIMIT ?"
    df = pd.read_sql_query(query, conn, params=(limit,))
    conn.close()
    return df

def add_user(user_id, username, first_name, last_name):
    conn = sqlite3.connect('rapido.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT OR IGNORE INTO users (user_id, username, first_name, last_name)
        VALUES (?, ?, ?, ?)
    ''', (user_id, username, first_name, last_name))
    
    conn.commit()
    conn.close()

def get_users_count():
    conn = sqlite3.connect('rapido.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    conn.close()
    return count

if __name__ == "__main__":
    init_db()
    print(f"📊 Тиражей в базе: {get_draws_count()}")
