
import sqlite3

DB_NAME = "lifeos.db"


def create_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    try:
        # ---------------------------------
        # USERS TABLE
        # ---------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)

        # ---------------------------------
        # TASKS TABLE
        # ---------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task TEXT NOT NULL,
                completed INTEGER DEFAULT 0,
                reminder_at TEXT
            )
        """)

        # ---------------------------------
        # STUDY PLANNER TABLE
        # ---------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS study_planner (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                subject TEXT NOT NULL,
                topic TEXT NOT NULL,
                study_date TEXT NOT NULL,
                study_time TEXT NOT NULL,
                completed INTEGER DEFAULT 0
            )
        """)

        # ---------------------------------
        # EXPENSES TABLE
        # ---------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                expense_date TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                payment_method TEXT DEFAULT 'Cash'
            )
        """)

        # ---------------------------------
        # INCOMES TABLE
        # ---------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS incomes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                income_date TEXT NOT NULL,
                payment_method TEXT DEFAULT 'Cash'
            )
        """)

        # ---------------------------------
        # GOALS TABLE
        # ---------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                goal_name TEXT NOT NULL,
                target_amount REAL NOT NULL,
                current_savings REAL DEFAULT 0,
                target_date TEXT NOT NULL
            )
        """)

        # ---------------------------------
        # BUDGETS TABLE
        # ---------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                month TEXT NOT NULL,
                amount REAL NOT NULL,
                UNIQUE(user_id, month)
            )
        """)

        # ---------------------------------
        # SAVINGS HISTORY TABLE
        # ---------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS savings_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                goal_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                saved_date TEXT NOT NULL
            )
        """)

        # ---------------------------------
        # DOCUMENTS TABLE
        # ---------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                document_name TEXT NOT NULL,
                category TEXT NOT NULL,
                file_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                upload_date TEXT NOT NULL
            )
        """)

        # ---------------------------------
        # AI CHAT HISTORY TABLES
        # ---------------------------------

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ai_chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                mode TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ai_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # ---------------------------------
        # CHECK AND ADD MISSING COLUMNS
        # ---------------------------------

        def add_column_if_missing(table, column, definition):
            cursor.execute(f"PRAGMA table_info({table})")
            existing_columns = [
                row[1] for row in cursor.fetchall()
            ]

            if column not in existing_columns:
                cursor.execute(
                    f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
                )

        tables = [
            "tasks",
            "study_planner",
            "expenses",
            "incomes",
            "goals",
            "budgets",
            "savings_history",
            "documents"
        ]

        for table in tables:
            add_column_if_missing(table, "user_id", "INTEGER")

        add_column_if_missing("tasks", "completed", "INTEGER DEFAULT 0")
        add_column_if_missing("tasks", "reminder_at", "TEXT")

        add_column_if_missing(
            "study_planner", "completed", "INTEGER DEFAULT 0"
        )

        add_column_if_missing(
            "expenses", "status", "TEXT DEFAULT 'Pending'"
        )

        add_column_if_missing(
            "expenses", "payment_method", "TEXT DEFAULT 'Cash'"
        )

        add_column_if_missing(
            "incomes", "payment_method", "TEXT DEFAULT 'Cash'"
        )

        # ---------------------------------
        # MULTI-USER MIGRATION
        # ---------------------------------

        cursor.execute("SELECT id FROM users ORDER BY id")
        users = cursor.fetchall()

        cursor.execute("SELECT COUNT(*) FROM users")
        total_users = cursor.fetchone()[0]

        unassigned_records = 0

        for table in tables:
            cursor.execute(
                f"SELECT COUNT(*) FROM {table} WHERE user_id IS NULL"
            )
            unassigned_records += cursor.fetchone()[0]

        if unassigned_records > 0:

            if total_users == 1:
                owner_id = users[0][0]

                for table in tables:
                    cursor.execute(
                        f"""
                        UPDATE {table}
                        SET user_id = ?
                        WHERE user_id IS NULL
                        """,
                        (owner_id,)
                    )

            else:
                raise RuntimeError(
                    "Unassigned records found with multiple or zero accounts. "
                    "Migration stopped safely to protect your data."
                )

        # ---------------------------------
        # BUDGET TABLE MIGRATION
        # ---------------------------------

        cursor.execute("PRAGMA index_list(budgets)")
        indexes = cursor.fetchall()

        has_correct_budget_index = False

        for index in indexes:
            if index[2] == 1:
                index_name = index[1].replace('"', '""')

                cursor.execute(
                    f'PRAGMA index_info("{index_name}")'
                )

                index_columns = [
                    row[2] for row in cursor.fetchall()
                ]

                if index_columns == ["user_id", "month"]:
                    has_correct_budget_index = True

        if not has_correct_budget_index:

            cursor.execute("""
                CREATE TABLE budgets_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    month TEXT NOT NULL,
                    amount REAL NOT NULL,
                    UNIQUE(user_id, month)
                )
            """)

            cursor.execute("""
                INSERT OR REPLACE INTO budgets_new
                (id, user_id, month, amount)
                SELECT id, user_id, month, amount
                FROM budgets
            """)

            cursor.execute("DROP TABLE budgets")
            cursor.execute(
                "ALTER TABLE budgets_new RENAME TO budgets"
            )

        # ---------------------------------
        # USER ID INDEXES
        # ---------------------------------

        for table in tables:
            cursor.execute(
                f"""
                CREATE INDEX IF NOT EXISTS idx_{table}_user
                ON {table}(user_id)
                """
            )

        # ---------------------------------
        # AI CHAT INDEXES
        # ---------------------------------

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_ai_chats_user
            ON ai_chats(user_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_ai_messages_user_chat
            ON ai_messages(user_id, chat_id)
        """)

        conn.commit()

        print("LifeOS database migration completed successfully!")
        print("Multi-user account support enabled!")
        print("AI Chat History tables created successfully!")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    create_database()
