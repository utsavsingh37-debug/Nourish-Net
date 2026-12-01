import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "nourishnet.db"


def connect():
    return sqlite3.connect(DB_PATH)


def initialize_database():

    with connect() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS donors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                food_type TEXT NOT NULL,
                quantity REAL NOT NULL,
                area TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                expiry_hours INTEGER NOT NULL,
                urgent INTEGER DEFAULT 0,
                notes TEXT DEFAULT '',
                status TEXT DEFAULT 'Listed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ngos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                area TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                capacity REAL NOT NULL,
                accepted_types TEXT DEFAULT 'All',
                meals_required INTEGER DEFAULT 0
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS allocations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                donor_id INTEGER,
                ngo_id INTEGER,
                quantity REAL,
                distance REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        count = conn.execute(
            "SELECT COUNT(*) FROM ngos"
        ).fetchone()[0]

        if count == 0:

            sample_ngos = [
                (
                    "Demo Community Kitchen",
                    "Connaught Place",
                    28.6315,
                    77.2167,
                    100,
                    "All",
                    150
                ),
                (
                    "Demo Food Support Centre",
                    "Hauz Khas",
                    28.5494,
                    77.2001,
                    80,
                    "Cooked Meals,Rice,Bread",
                    100
                ),
                (
                    "Demo Relief Centre",
                    "Noida Sector 18",
                    28.5708,
                    77.3261,
                    120,
                    "All",
                    200
                ),
                (
                    "Demo Community Hub",
                    "Gurugram Cyber Hub",
                    28.4950,
                    77.0890,
                    90,
                    "Fruits,Vegetables,Packaged Food",
                    100
                ),
                (
                    "Demo Support Kitchen",
                    "Saket",
                    28.5245,
                    77.2066,
                    70,
                    "All",
                    90
                )
            ]

            conn.executemany("""
                INSERT INTO ngos
                (
                    name, area, latitude, longitude,
                    capacity, accepted_types, meals_required
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, sample_ngos)


def get_donors():

    with connect() as conn:

        return __import__("pandas").read_sql_query(
            "SELECT * FROM donors ORDER BY id DESC",
            conn
        )


def get_ngos():

    with connect() as conn:

        return __import__("pandas").read_sql_query(
            "SELECT * FROM ngos ORDER BY id",
            conn
        )


def add_donation(
    name,
    food_type,
    quantity,
    area,
    latitude,
    longitude,
    expiry,
    urgent,
    notes
):

    with connect() as conn:

        cursor = conn.execute("""
            INSERT INTO donors
            (
                name, food_type, quantity, area,
                latitude, longitude, expiry_hours,
                urgent, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name,
            food_type,
            quantity,
            area,
            latitude,
            longitude,
            expiry,
            int(urgent),
            notes
        ))

        donation_id = cursor.lastrowid

        conn.execute("""
            INSERT INTO notifications (message)
            VALUES (?)
        """, (
            f"New donation #{donation_id}: {quantity} kg from {name}",
        ))

        return donation_id


def update_ngo(
    ngo_id,
    capacity,
    accepted_types,
    meals_required
):

    with connect() as conn:

        conn.execute("""
            UPDATE ngos
            SET capacity = ?,
                accepted_types = ?,
                meals_required = ?
            WHERE id = ?
        """, (
            capacity,
            accepted_types,
            meals_required,
            int(ngo_id)
        ))


def update_status(donation_id, status):

    with connect() as conn:

        conn.execute("""
            UPDATE donors
            SET status = ?
            WHERE id = ?
        """, (
            status,
            int(donation_id)
        ))

        conn.execute("""
            INSERT INTO notifications (message)
            VALUES (?)
        """, (
            f"Donation #{donation_id} status updated to {status}",
        ))


def save_allocations(results):

    with connect() as conn:

        conn.execute("DELETE FROM allocations")

        for item in results:

            conn.execute("""
                INSERT INTO allocations
                (donor_id, ngo_id, quantity, distance)
                VALUES (?, ?, ?, ?)
            """, (
                int(item["Donor_ID"]),
                int(item["NGO_ID"]),
                float(item["Amount_kg"]),
                float(item["Distance_km"])
            ))

        conn.execute("""
            INSERT INTO notifications (message)
            VALUES (?)
        """, (
            f"Smart matching generated {len(results)} allocation suggestions.",
        ))


def get_allocations():

    with connect() as conn:

        return __import__("pandas").read_sql_query("""
            SELECT
                a.id,
                d.name AS Donor,
                d.food_type AS Food,
                n.name AS NGO,
                a.quantity AS Amount_kg,
                a.distance AS Distance_km
            FROM allocations a
            JOIN donors d ON a.donor_id = d.id
            JOIN ngos n ON a.ngo_id = n.id
            ORDER BY a.id
        """, conn)


def get_notifications():

    with connect() as conn:

        return __import__("pandas").read_sql_query("""
            SELECT message, created_at
            FROM notifications
            ORDER BY id DESC
            LIMIT 20
        """, conn)