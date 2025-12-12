import os
import psycopg2
from psycopg2.extras import RealDictCursor

class DBConnection:
    def __init__(self, db_name):
        self.host = os.getenv('DB_HOST', '127.0.0.1')
        self.port = os.getenv('DB_PORT', '5433')
        self.user = os.getenv('DB_USER', 'postgres')
        self.password = os.getenv('DB_PASSWORD', 'dbpassword123')
        self.db_name = db_name

    def get_connection(self):
        try:
            conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                dbname=self.db_name
            )
            return conn
        except Exception as e:
            print(f"❌ DB Connection Failed to {self.db_name}: {e}")
            raise e

    def execute_query(self, query, params=None, fetch_one=False, commit=False):
        conn = self.get_connection()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query, params)
                
                # BUG FIX: Fetch data BEFORE committing if requested
                result = None
                if fetch_one:
                    result = cur.fetchone()
                else:
                    # If not fetch_one, check if we should fetch all (unless it's just an update)
                    # For simplicity in this helper, if fetch_one is False, we assume fetchall 
                    # ONLY if commit is False. But if commit is True, we usually don't return list.
                    # Let's keep it safe:
                    if not commit and cur.description:
                         result = cur.fetchall()

                if commit:
                    conn.commit()
                    # If we fetched something (like RETURNING id), return it. 
                    # Otherwise return True to indicate success.
                    return result if result else True
                
                return result if result else cur.fetchall()

        except Exception as e:
            if commit: conn.rollback()
            raise e
        finally:
            conn.close()