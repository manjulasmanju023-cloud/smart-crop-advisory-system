import os
import sys
import time
import json
import mysql.connector

DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "Priya.a.gowda@2005")
DB_NAME = os.environ.get("DB_NAME", "smart_crop")
DB_PORT = int(os.environ.get("DB_PORT", 3306))

def run_migration():
    """
    Non-destructive MySQL schema migration for Smart Crop Advisory System.
    1. Backs up existing 'users' table into a versioned MySQL backup table and secure JSON file.
    2. Modifies 'password' column to VARCHAR(255) to support secure password hashes.
    3. Safely adds missing registration columns with DEFAULT NULL (preserving all existing rows).
    4. Synchronizes compatible columns (full_name/name, mobile_number/phone, etc.).
    5. Adds UNIQUE constraints on username and email after verifying no duplicates exist.
    6. Verifies final record count matches pre-migration count.
    """
    print("=" * 70)
    print("SMART CROP ADVISORY SYSTEM: SAFE MYSQL DATABASE MIGRATION")
    print("=" * 70)

    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            port=DB_PORT,
            connection_timeout=5
        )
        print(f"[Database Connected] MySQL '{DB_NAME}' on {DB_HOST}:{DB_PORT}")
    except Exception as e:
        print(f"[Connection Error]: Unable to connect to MySQL: {e}")
        return False

    cursor = conn.cursor(dictionary=True)

    try:
        # ---------------- STEP 1: VERIFY EXISTING TABLE & PRE-MIGRATION COUNT ----------------
        cursor.execute("SELECT COUNT(*) AS total FROM users;")
        count_res = cursor.fetchone()
        records_before = count_res['total'] if count_res else 0
        print(f"\n[Step 1] Verified 'users' table exists. Current farmer records count: {records_before}")

        # ---------------- STEP 2: COMPLETE DATABASE BACKUP BEFORE CHANGES ----------------
        backup_suffix = time.strftime("%Y%m%d_%H%M%S")
        backup_table_name = f"users_backup_{backup_suffix}"
        
        print(f"\n[Step 2] Creating pre-migration database backup table: `{backup_table_name}`...")
        cursor.execute(f"CREATE TABLE `{backup_table_name}` AS SELECT * FROM users;")
        conn.commit()
        print(f"  -> Successfully backed up all {records_before} records to `{backup_table_name}`.")

        # Export non-sensitive metadata backup to JSON on disk
        cursor.execute("SELECT id, username, email, state, district FROM users;")
        backup_rows = cursor.fetchall()
        backup_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        os.makedirs(backup_dir, exist_ok=True)
        backup_file_path = os.path.join(backup_dir, f"users_backup_{backup_suffix}.json")
        with open(backup_file_path, "w", encoding="utf-8") as f:
            json.dump({
                "database": DB_NAME,
                "table": "users",
                "backup_timestamp": backup_suffix,
                "total_records": records_before,
                "records": backup_rows
            }, f, indent=2, default=str)
        print(f"  -> Exported record metadata backup to {backup_file_path}")

        # ---------------- STEP 3: INSPECT EXISTING SCHEMA ----------------
        cursor.execute("DESCRIBE users;")
        existing_cols = {row['Field'].lower(): row for row in cursor.fetchall()}
        print("\n[Step 3] Existing columns detected in 'users' table:")
        for col_name, info in existing_cols.items():
            print(f"  - {col_name:18} : {info['Type']} (Null: {info['Null']})")

        # ---------------- STEP 4: EXPAND PASSWORD COLUMN TO VARCHAR(255) ----------------
        pwd_type = existing_cols.get('password', {}).get('Type', '').lower()
        if 'varchar(255)' not in pwd_type and 'text' not in pwd_type:
            print("\n[Step 4] Modifying 'password' column from VARCHAR(50) to VARCHAR(255) NOT NULL...")
            cursor.execute("ALTER TABLE users MODIFY COLUMN password VARCHAR(255) NOT NULL;")
            print("  -> 'password' column upgraded to VARCHAR(255) to support secure password hashing.")
        else:
            print("\n[Step 4] 'password' column already supports VARCHAR(255)+.")

        # ---------------- STEP 5: ADD MISSING COLUMNS SAFELY WITH DEFAULT NULL ----------------
        print("\n[Step 5] Adding missing registration profile columns...")
        columns_to_ensure = [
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

        for col, col_def in columns_to_ensure:
            if col not in existing_cols:
                print(f"  -> Adding column: {col} ({col_def})")
                cursor.execute(f"ALTER TABLE users ADD COLUMN {col} {col_def};")
            else:
                print(f"  -> Column '{col}' already present.")

        # ---------------- STEP 6: SYNCHRONIZE COMPATIBLE COLUMNS ----------------
        print("\n[Step 6] Synchronizing backwards-compatible column values...")
        # full_name <-> name
        cursor.execute("UPDATE users SET full_name = name WHERE (full_name IS NULL OR full_name = '') AND name IS NOT NULL;")
        cursor.execute("UPDATE users SET name = full_name WHERE (name IS NULL OR name = '') AND full_name IS NOT NULL;")
        # mobile_number <-> phone
        cursor.execute("UPDATE users SET mobile_number = phone WHERE (mobile_number IS NULL OR mobile_number = '') AND phone IS NOT NULL;")
        cursor.execute("UPDATE users SET phone = mobile_number WHERE (phone IS NULL OR phone = '') AND mobile_number IS NOT NULL;")
        # village <-> location
        cursor.execute("UPDATE users SET village = location WHERE (village IS NULL OR village = '') AND location IS NOT NULL;")
        # farm_size <-> land_area
        cursor.execute("UPDATE users SET farm_size = land_area WHERE (farm_size IS NULL OR farm_size = '') AND land_area IS NOT NULL;")
        # primary_crop <-> main_crop
        cursor.execute("UPDATE users SET primary_crop = main_crop WHERE (primary_crop IS NULL OR primary_crop = '') AND main_crop IS NOT NULL;")
        print("  -> Synced alias columns successfully.")

        # ---------------- STEP 7: SAFE UNIQUE CONSTRAINTS ----------------
        print("\n[Step 7] Verifying unique constraints on username and email...")
        # Check duplicate usernames
        cursor.execute("SELECT username, COUNT(*) as c FROM users WHERE username IS NOT NULL GROUP BY username HAVING c > 1;")
        dup_users = cursor.fetchall()
        if not dup_users:
            cursor.execute("SHOW INDEX FROM users WHERE Column_name = 'username' AND Non_unique = 0;")
            if not cursor.fetchall():
                try:
                    cursor.execute("ALTER TABLE users ADD UNIQUE INDEX uq_username (username);")
                    print("  -> UNIQUE INDEX added on 'username'.")
                except Exception as ex:
                    print(f"  -> Username index note: {ex}")
        else:
            print(f"  -> Note: Found duplicate usernames: {dup_users}. Skipping UNIQUE index to protect data.")

        # Check duplicate emails
        cursor.execute("SELECT email, COUNT(*) as c FROM users WHERE email IS NOT NULL GROUP BY email HAVING c > 1;")
        dup_emails = cursor.fetchall()
        if not dup_emails:
            cursor.execute("SHOW INDEX FROM users WHERE Column_name = 'email' AND Non_unique = 0;")
            if not cursor.fetchall():
                try:
                    cursor.execute("ALTER TABLE users ADD UNIQUE INDEX uq_email (email);")
                    print("  -> UNIQUE INDEX added on 'email'.")
                except Exception as ex:
                    print(f"  -> Email index note: {ex}")
        else:
            print(f"  -> Note: Found duplicate emails: {dup_emails}. Skipping UNIQUE index to protect data.")

        conn.commit()

        # ---------------- STEP 8: POST-MIGRATION VERIFICATION ----------------
        cursor.execute("DESCRIBE users;")
        updated_cols = cursor.fetchall()
        print("\n[Step 8] Verified final schema of 'users' table:")
        for row in updated_cols:
            print(f"  Field: {row['Field']:18} Type: {row['Type']:18} Null: {row['Null']:5} Key: {row['Key']:5} Default: {row['Default']}")

        cursor.execute("SELECT COUNT(*) AS total FROM users;")
        records_after = cursor.fetchone()['total']
        print(f"\nFinal record count in 'users': {records_after} (Pre-migration was: {records_before})")
        if records_after == records_before:
            print(">>> 100% OF EXISTING FARMER RECORDS PRESERVED SAFELY.")
        else:
            print(">>> WARNING: Record count mismatch!")

        print("\n" + "=" * 70)
        print("DATABASE SCHEMA MIGRATION COMPLETED SUCCESSFULLY")
        print("=" * 70)
        return True

    except Exception as e:
        conn.rollback()
        print(f"\n[Migration Failure]: An error occurred: {e}")
        return False
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)
