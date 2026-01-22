import sqlite3
from datetime import datetime, timedelta

DB_PATH = "gpu_stock.db"

def init_db():
    """Initialize the database with the required table."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gpu_stock_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            gpu_id TEXT,
            gpu_name TEXT,
            cloud_type TEXT,
            available_count INTEGER,
            stock_status TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON gpu_stock_history (timestamp)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_gpu_id ON gpu_stock_history (gpu_id)")
    
    # Favorites table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS favorites (
            gpu_id TEXT PRIMARY KEY
        )
    """)
    
    conn.commit()
    conn.close()

def save_stock(data):
    """Save the fetched stock data to the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # We expect data to be a list of GPU dictionaries
    for gpu in data:
        # Assuming we are just tracking secure cloud for now based on the query, 
        # but the input data structure should determine this.
        # This function expects 'gpu' to have keys: id, displayName, stockStatus, count, cloudType (optional)
        
        gpu_id = gpu.get('id')
        name = gpu.get('displayName')
        status = gpu.get('stockStatus')
        count = gpu.get('count', 0)
        cloud_type = gpu.get('cloudType', 'secure') # default to secure if not specified
        
        cursor.execute("""
            INSERT INTO gpu_stock_history (gpu_id, gpu_name, cloud_type, available_count, stock_status)
            VALUES (?, ?, ?, ?, ?)
        """, (gpu_id, name, cloud_type, count, status))
        
    conn.commit()
    conn.close()

def toggle_favorite(gpu_id):
    """Toggle favorite status for a GPU."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT 1 FROM favorites WHERE gpu_id = ?", (gpu_id,))
    if cursor.fetchone():
        cursor.execute("DELETE FROM favorites WHERE gpu_id = ?", (gpu_id,))
    else:
        cursor.execute("INSERT INTO favorites (gpu_id) VALUES (?)", (gpu_id,))
        
    conn.commit()
    conn.close()

def get_favorites():
    """Get list of favorite GPU IDs."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT gpu_id FROM favorites")
    rows = cursor.fetchall()
    conn.close()
    return {row[0] for row in rows}

def get_history(hours=24):
    """
    Get the total available GPU count history for the last N hours.
    Returns a list of (timestamp_str, total_count, favorite_count) tuples.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    start_time = datetime.now() - timedelta(hours=hours)
    
    # Get all favorites first to filter in SQL or python
    # Doing it in python for flexibility if list is small, or SQL join if large.
    # SQL join is cleaner.
    
    # Aggregate total count and favorite count per minute
    # We use a LEFT JOIN on favorites to check if a gpu is favorite
    cursor.execute("""
        SELECT 
            strftime('%Y-%m-%d %H:%M', h.timestamp) as ts, 
            SUM(h.available_count) as total_count,
            SUM(CASE WHEN f.gpu_id IS NOT NULL THEN h.available_count ELSE 0 END) as fav_count
        FROM gpu_stock_history h
        LEFT JOIN favorites f ON h.gpu_id = f.gpu_id
        WHERE h.timestamp >= ?
        GROUP BY ts
        ORDER BY ts ASC
    """, (start_time,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return rows
