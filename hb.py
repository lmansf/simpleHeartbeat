import mysql.connector
from mysql.connector import Error
from datetime import datetime
import time

HOST = "localhost"      # or "127.0.0.1"
PORT = 3306             # default MySQL port
DATABASE = "db_name"  # your schema/database name
USERNAME = "User_name"            # your MySQL user
PASSWORD = "PASSWORD"  # your MySQL password

HEARTBEAT_INTERVAL_SECONDS = 120  # 2 minutes


def get_connection():
    return mysql.connector.connect(
        host=HOST,
        port=PORT,
        user=USERNAME,
        password=PASSWORD,
        database=DATABASE,
    )


def ensure_hb_logs_table(conn):
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS hb_logs (
        id INT AUTO_INCREMENT PRIMARY KEY,
        hb_time TIMESTAMP NOT NULL,
        status VARCHAR(20) NOT NULL,
        message TEXT NULL
    )
    """
    cursor = conn.cursor()
    cursor.execute(create_table_sql)
    conn.commit()
    cursor.close()


def log_heartbeat(conn, status, message=None):
    insert_sql = """
        INSERT INTO hb_logs (hb_time, status, message)
        VALUES (%s, %s, %s)
    """
    cursor = conn.cursor()
    cursor.execute(insert_sql, (datetime.utcnow(), status, message))
    conn.commit()
    cursor.close()


def run_heartbeat_loop():
    print("Starting database heartbeat. Press Ctrl+C to stop.")
    while True:
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT 1")  # simple connectivity test
            _ = cursor.fetchone()

            # Make sure hb_logs exists, then log success
            ensure_hb_logs_table(conn)
            log_heartbeat(conn, status="OK", message="Connection successful")

            print(f"[{datetime.now()}] Heartbeat logged with status=OK")

            cursor.close()
            conn.close()
        except Error as e:
            # On failure, try to log the error if we can connect at least enough to insert.
            print(f"[{datetime.now()}] MySQL error during heartbeat: {e}")
            try:
                conn = get_connection()
                ensure_hb_logs_table(conn)
                log_heartbeat(conn, status="ERROR", message=str(e))
                conn.close()
            except Exception:
                # If we can't even connect to log the error, just continue.
                pass

        time.sleep(HEARTBEAT_INTERVAL_SECONDS)


if __name__ == "__main__":
    run_heartbeat_loop()