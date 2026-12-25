import os
import sys
import time
import sqlite3
import traceback

# Try importing mysql.connector
try:
    import mysql.connector
    from mysql.connector import errorcode
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False
    print("[Database Warning]: mysql-connector-python is not installed.")

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "Priya.a.gowda@2005")
DB_NAME = os.environ.get("DB_NAME", "smart_crop")
DB_PORT = int(os.environ.get("DB_PORT", 3306))

SQLITE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smart_crop.db")

_last_mysql_error = None
_last_mysql_attempt = 0.0
_tables_initialized = False
MYSQL_COOLDOWN_SECONDS = 4.0

def get_connection():
    """
    Connects to MySQL server first.
    If MySQL server is currently stopped or unreachable, gracefully falls back to SQLite.
    Never alters or destroys existing tables or records.
    """
    global _last_mysql_error, _last_mysql_attempt

    now = time.time()
    can_try_mysql = MYSQL_AVAILABLE and ((now - _last_mysql_attempt) > MYSQL_COOLDOWN_SECONDS or _last_mysql_error is None)

    if can_try_mysql:
        hosts_to_try = [DB_HOST]
        if "127.0.0.1" not in hosts_to_try:
            hosts_to_try.append("127.0.0.1")

        for h in hosts_to_try:
            try:
                # First attempt direct connection to the target database
                conn = mysql.connector.connect(
                    host=h,
                    user=DB_USER,
                    password=DB_PASSWORD,
                    database=DB_NAME,
                    port=DB_PORT,
                    connection_timeout=1
                )
                _last_mysql_error = None
                return conn, "mysql"
            except mysql.connector.Error as err:
                _last_mysql_error = f"Host={h}:{DB_PORT}, Code={err.errno}, Msg={err.msg}"
                _last_mysql_attempt = time.time()
                # If database does not exist, attempt to create it
                if err.errno == errorcode.ER_BAD_DB_ERROR or err.errno == 1049:
                    try:
                        temp_conn = mysql.connector.connect(
                            host=h,
                            user=DB_USER,
                            password=DB_PASSWORD,
                            port=DB_PORT,
                            connection_timeout=1
                        )
                        temp_cur = temp_conn.cursor()
                        temp_cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` DEFAULT CHARACTER SET utf8mb4;")
                        temp_conn.commit()
                        temp_cur.close()
                        temp_conn.close()
                        # Reconnect to newly created database
                        conn = mysql.connector.connect(
                            host=h,
                            user=DB_USER,
                            password=DB_PASSWORD,
                            database=DB_NAME,
                            port=DB_PORT,
                            connection_timeout=1
                        )
                        _last_mysql_error = None
                        return conn, "mysql"
                    except Exception as create_err:
                        _last_mysql_error = f"Database creation failed: {create_err}"
            except Exception as ex:
                _last_mysql_error = f"Connection error: {type(ex).__name__}: {str(ex)}"
                _last_mysql_attempt = time.time()

    # Fallback to local SQLite if MySQL is unreachable
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    return conn, "sqlite"

def get_table_columns(table_name):
    """
    Returns a set of lowercase column names existing in the specified table.
    Works for both MySQL and SQLite.
    """
    conn = None
    try:
        conn, engine = get_connection()
        cursor = conn.cursor()
        columns = set()
        if engine == "mysql":
            cursor.execute(f"SHOW COLUMNS FROM `{table_name}`;")
            for row in cursor.fetchall():
                columns.add(row[0].lower())
        else:
            cursor.execute(f"PRAGMA table_info({table_name});")
            for row in cursor.fetchall():
                columns.add(row[1].lower())
        cursor.close()
        conn.close()
        return columns
    except Exception as e:
        if conn:
            try:
                conn.close()
            except Exception:
                pass
        return set()

def query_db(query, args=(), one=False, commit=False):
    """
    Executes a query safely with parameterized statements.
    Handles cursor lifecycle, rollbacks on error, and automatic resource cleanup.
    """
    conn = None
    cursor = None
    try:
        conn, engine = get_connection()
        if engine == "mysql":
            cursor = conn.cursor(dictionary=True)
            cursor.execute(query, args)
            if commit:
                conn.commit()
                last_id = cursor.lastrowid
                cursor.close()
                conn.close()
                return last_id
            rv = cursor.fetchall()
            cursor.close()
            conn.close()
            return (rv[0] if rv else None) if one else rv
        else:
            # SQLite parameter conversion
            sqlite_query = query.replace("%s", "?")
            cursor = conn.cursor()
            cursor.execute(sqlite_query, args)
            if commit:
                conn.commit()
                last_id = cursor.lastrowid
                cursor.close()
                conn.close()
                return last_id
            rows = cursor.fetchall()
            rv = [dict(row) for row in rows]
            cursor.close()
            conn.close()
            return (rv[0] if rv else None) if one else rv

    except Exception as e:
        if conn and commit:
            try:
                conn.rollback()
            except Exception:
                pass
        if cursor:
            try:
                cursor.close()
            except Exception:
                pass
        if conn:
            try:
                conn.close()
            except Exception:
                pass
        raise e

def safe_init_tables_if_needed():
    """
    Idempotent, non-destructive table initialization and schema migration.
    - Uses CREATE TABLE IF NOT EXISTS.
    - Automatically adds state and district columns to users table if missing.
    - Preserves all existing farmer accounts and data.
    """
    global _tables_initialized
    conn = None
    cursor = None
    try:
        conn, engine = get_connection()
        cursor = conn.cursor()

        if engine == "mysql":
            # 1. Users Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100),
                username VARCHAR(50) UNIQUE,
                email VARCHAR(120) UNIQUE,
                phone VARCHAR(20),
                password VARCHAR(255) NOT NULL,
                state VARCHAR(100) DEFAULT NULL,
                district VARCHAR(100) DEFAULT NULL,
                location VARCHAR(150) DEFAULT NULL,
                land_area VARCHAR(50) DEFAULT NULL,
                soil_type VARCHAR(50) DEFAULT NULL,
                main_crop VARCHAR(50) DEFAULT NULL,
                role VARCHAR(20) DEFAULT 'farmer',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            # Safe column migration for existing MySQL users table
            cursor.execute("SHOW COLUMNS FROM users;")
            existing_cols = {row[0].lower() for row in cursor.fetchall()}

            safe_cols = [
                ("full_name", "VARCHAR(100) DEFAULT NULL"),
                ("name", "VARCHAR(100) DEFAULT NULL"),
                ("mobile_number", "VARCHAR(20) DEFAULT NULL"),
                ("phone", "VARCHAR(20) DEFAULT NULL"),
                ("state", "VARCHAR(100) DEFAULT NULL"),
                ("district", "VARCHAR(100) DEFAULT NULL"),
                ("village", "VARCHAR(150) DEFAULT NULL"),
                ("location", "VARCHAR(150) DEFAULT NULL"),
                ("farm_size", "VARCHAR(50) DEFAULT NULL"),
                ("land_area", "VARCHAR(50) DEFAULT NULL"),
                ("soil_type", "VARCHAR(50) DEFAULT NULL"),
                ("primary_crop", "VARCHAR(100) DEFAULT NULL"),
                ("main_crop", "VARCHAR(100) DEFAULT NULL"),
                ("role", "VARCHAR(20) DEFAULT 'farmer'"),
                ("created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
            ]

            for col_name, col_def in safe_cols:
                if col_name not in existing_cols:
                    try:
                        cursor.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def};")
                    except Exception as _e:
                        print(f"[Migration Notice {col_name}]:", _e)

            # Ensure password column is VARCHAR(255)
            try:
                cursor.execute("ALTER TABLE users MODIFY COLUMN password VARCHAR(255) NOT NULL;")
            except Exception as _e:
                pass

            # 2. Crop Recommendations Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS crop_recommendations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                nitrogen FLOAT NOT NULL,
                phosphorus FLOAT NOT NULL,
                potassium FLOAT NOT NULL,
                temperature FLOAT NOT NULL,
                humidity FLOAT NOT NULL,
                ph FLOAT NOT NULL,
                rainfall FLOAT NOT NULL,
                recommended_crop VARCHAR(100) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            # 3. Disease History Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS disease_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                image_path VARCHAR(255) NOT NULL,
                disease_name VARCHAR(150) NOT NULL,
                remedy TEXT NOT NULL,
                confidence FLOAT DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            # 4. Market Price Cache Table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS market_price_cache (
                id INT AUTO_INCREMENT PRIMARY KEY,
                state VARCHAR(100) NOT NULL,
                district VARCHAR(100) NOT NULL,
                market VARCHAR(150) NOT NULL,
                commodity VARCHAR(100) NOT NULL,
                variety VARCHAR(100) DEFAULT 'Standard',
                min_price DECIMAL(10, 2) NOT NULL,
                max_price DECIMAL(10, 2) NOT NULL,
                modal_price DECIMAL(10, 2) NOT NULL,
                price_date DATE NOT NULL,
                source VARCHAR(100) DEFAULT 'AGMARKNET',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_comm (commodity),
                INDEX idx_dist (district),
                INDEX idx_state (state)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            conn.commit()

        else:
            # SQLite Schema
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                username TEXT UNIQUE,
                email TEXT UNIQUE,
                phone TEXT,
                password TEXT NOT NULL,
                state TEXT,
                district TEXT,
                location TEXT,
                land_area TEXT,
                soil_type TEXT,
                main_crop TEXT,
                role TEXT DEFAULT 'farmer',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            # Safe column check in SQLite
            cursor.execute("PRAGMA table_info(users);")
            existing_cols = {row[1].lower() for row in cursor.fetchall()}
            for col in ["full_name", "mobile_number", "village", "farm_size", "primary_crop", "state", "district"]:
                if col not in existing_cols:
                    try:
                        cursor.execute(f"ALTER TABLE users ADD COLUMN {col} TEXT;")
                    except Exception:
                        pass

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS crop_recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                nitrogen REAL,
                phosphorus REAL,
                potassium REAL,
                temperature REAL,
                humidity REAL,
                ph REAL,
                rainfall REAL,
                recommended_crop TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS disease_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                image_path TEXT,
                disease_name TEXT,
                remedy TEXT,
                confidence REAL DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS market_price_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                state TEXT NOT NULL,
                district TEXT NOT NULL,
                market TEXT NOT NULL,
                commodity TEXT NOT NULL,
                variety TEXT DEFAULT 'Standard',
                min_price REAL NOT NULL,
                max_price REAL NOT NULL,
                modal_price REAL NOT NULL,
                price_date TEXT NOT NULL,
                source TEXT DEFAULT 'AGMARKNET',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """)

            conn.commit()

        cursor.close()
        conn.close()
        _tables_initialized = True
        print(f"[Database] Active engine: {engine.upper()} (tables verified)")

    except Exception as e:
        print("[Database safe_init Notice]:", e)
        if cursor:
            try:
                cursor.close()
            except Exception:
                pass
        if conn:
            try:
                conn.close()
            except Exception:
                pass

def get_last_mysql_error():
    return _last_mysql_error

# Auto-initialize on import
try:
    safe_init_tables_if_needed()
except Exception as _e:
    pass
