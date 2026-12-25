import mysql.connector

hosts = ['127.0.0.1', 'localhost']
connected = False

for h in hosts:
    try:
        conn = mysql.connector.connect(
            host=h,
            user='root',
            password='Priya.a.gowda@2005',
            database='smart_crop',
            port=3306,
            connection_timeout=3
        )
        print(f"SUCCESS: Connected to MySQL on {h}:3306!")
        cur = conn.cursor(dictionary=True)
        cur.execute("SHOW TABLES;")
        print("Tables in smart_crop:", [list(r.values())[0] for r in cur.fetchall()])
        cur.execute("DESCRIBE users;")
        print("\nColumns in 'users' table:")
        for col in cur.fetchall():
            print(f"  Field: {col['Field']:15} Type: {col['Type']:15} Null: {col['Null']:5} Key: {col['Key']:5} Default: {col['Default']}")
        cur.close()
        conn.close()
        connected = True
        break
    except Exception as e:
        print(f"Connection failed on {h}: {type(e).__name__} - {e}")

if not connected:
    print("Could not connect directly to MySQL in this environment.")
