import os
import sys
import io
import traceback

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 60)
print("SMART CROP ADVISORY SYSTEM - DATABASE DIAGNOSTIC")
print("=" * 60)

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "Priya.a.gowda@2005")
DB_NAME = os.environ.get("DB_NAME", "smart_crop")
DB_PORT = int(os.environ.get("DB_PORT", 3306))

print(f"Configuration: Host={DB_HOST}, Port={DB_PORT}, User={DB_USER}, Database={DB_NAME}")
print(f"Password set: {'Yes (length ' + str(len(DB_PASSWORD)) + ')' if DB_PASSWORD else 'No'}")

# Check mysql.connector
try:
    import mysql.connector
    from mysql.connector import errorcode
    print(f"mysql-connector-python installed: v{mysql.connector.__version__}")
except ImportError:
    print("ERROR: mysql-connector-python is NOT installed!")
    sys.exit(1)

# Test 1: Connect to MySQL Server (hosts: localhost, 127.0.0.1)
hosts_to_try = [DB_HOST]
if "127.0.0.1" not in hosts_to_try:
    hosts_to_try.append("127.0.0.1")

connected_cnx = None
active_host = None

for h in hosts_to_try:
    print(f"\nAttempting MySQL connection to host '{h}:{DB_PORT}' as user '{DB_USER}'...")
    try:
        cnx = mysql.connector.connect(
            host=h,
            user=DB_USER,
            password=DB_PASSWORD,
            port=DB_PORT,
            connection_timeout=4
        )
        print(f"SUCCESS: Connected to MySQL Server on {h}:{DB_PORT}!")
        connected_cnx = cnx
        active_host = h
        break
    except mysql.connector.Error as err:
        print(f"FAILED on {h}: MySQL Error [{err.errno}] ({err.sqlstate}): {err.msg}")
    except Exception as e:
        print(f"FAILED on {h}: General Exception: {type(e).__name__}: {str(e)}")

if not connected_cnx:
    print("\n" + "!" * 60)
    print("MYSQL CONNECTION SUMMARY: Could not establish connection to MySQL.")
    print("Common reasons:")
    print("1. Windows Service 'MySQL97' is currently stopped.")
    print("   To start it: Open cmd as Administrator and run: net start MySQL97")
    print("   Or: Open Services (services.msc) -> find 'MySQL97' -> click Start.")
    print("2. Incorrect root password.")
    print("3. MySQL is listening on another port.")
    print("!" * 60)
else:
    try:
        cur = connected_cnx.cursor(dictionary=True)
        cur.execute("SHOW DATABASES;")
        dbs = [row['Database'] for row in cur.fetchall()]
        print(f"\nAvailable MySQL Databases: {dbs}")

        if DB_NAME in dbs:
            print(f"Database '{DB_NAME}' exists!")
            cur.execute(f"USE {DB_NAME};")
            cur.execute("SHOW TABLES;")
            tables = [list(row.values())[0] for row in cur.fetchall()]
            print(f"Tables in '{DB_NAME}': {tables}")

            if "users" in tables:
                cur.execute("DESCRIBE users;")
                print("\nColumns in 'users' table:")
                for col in cur.fetchall():
                    print(f"  - {col['Field']} ({col['Type']}), Null={col['Null']}, Key={col['Key']}, Default={col['Default']}")
            else:
                print("Table 'users' DOES NOT EXIST in database smart_crop!")
        else:
            print(f"Database '{DB_NAME}' DOES NOT EXIST yet!")
        
        cur.close()
        connected_cnx.close()
    except Exception as e:
        print(f"Error querying MySQL metadata: {e}")
        traceback.print_exc()

print("\n" + "=" * 60)
print("DIAGNOSTIC COMPLETE")
print("=" * 60)
