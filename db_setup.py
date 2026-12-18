# -*- coding: utf-8 -*-
"""
Idempotent MySQL setup & Excel data seeder for AJO LOGISTICS.
Ensures database 'ajo_transports', tables (vehicles, trip_expenses, drivers,
driver_expenses, app_settings), the 47 Sep/Oct 2026 trip records, and default drivers exist.

AJO LOGISTICS - MySQL Database Setup
Supports Local MySQL and Railway Cloud MySQL.
"""
import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host": (
        os.getenv("MYSQLHOST")
        or os.getenv("MYSQL_HOST")
        or "127.0.0.1"
    ),

    "port": int(
        os.getenv("MYSQLPORT")
        or os.getenv("MYSQL_PORT")
        or "3306"
    ),

    "user": (
        os.getenv("MYSQLUSER")
        or os.getenv("MYSQL_USER")
        or "root"
    ),

    "password": (
        os.getenv("MYSQLPASSWORD")
        or os.getenv("MYSQL_PASSWORD")
        or ""
    ),
}
DB_NAME = (
    os.getenv("MYSQL_DB")
    or os.getenv("MYSQLDATABASE")
    or "ajo_transports"
)

if not DB_CONFIG["password"]:
    raise RuntimeError(
        "MySQL password missing. "
        "Please configure MYSQL_PASSWORD."
    )

# The 47 unique trips from the September & October 2026 Excel reports
INITIAL_EXCEL_TRIPS = [
    ("2026-09-14", "TN 66 AL 1485", "Coimbatore", "Viralimalai", "", 8000, 2000, 300, 1360, 0, 0),
    ("2026-09-15", "TN 66 AL 1485", "Viralimalai", "Chennai", "", 12500, 10000, 1500, 2100, 0, 1100),
    ("2026-09-18", "TN 66 AL 1485", "Chennai", "Coimbatore", "", 16000, 6000, 1500, 2720, 0, 0),
    ("2026-09-19", "TN 66 AL 1485", "Coimbatore", "Neyveli, Chennai", "", 40000, 18000, 1500, 6800, 0, 0),
    ("2026-09-23", "TN 66 AL 1485", "Chennai", "Trichy", "", 13500, 0, 500, 2295, 0, 0),
    ("2026-09-25", "TN 66 AL 1485", "Viralimali", "Coimbatore", "Rajalingam (AD-6000)", 7500, 5000, 0, 1275, 0, 1500),
    ("2026-09-26", "TN 66 AL 1485", "Coimbatore", "Trichy", "", 13000, 3000, 300, 2210, 0, 0),
    ("2026-09-26", "TN 38 DK 0813", "Coimbatore", "Chennai", "", 8000, 4000, 600, 1280, 0, 0),
    ("2026-09-28", "TN 66 AL 1485", "Trichy", "Mysure", "Ravi", 16000, 5000, 500, 2720, 0, 0),
    ("2026-09-28", "TN 38 DK 0813", "Chennai", "Trichy", "", 7500, 3000, 500, 1200, 0, 0),
    ("2026-09-29", "TN 66 AL 1485", "Mysore", "Velore", "", 19000, 5000, 1500, 3230, 0, 0),
    ("2026-09-30", "TN 38 DK 0813", "Viralimalai", "Chennai", "ANG  diesel -3000  AD-3000", 6500, 3000, 500, 1040, 0, 0),
    ("2026-10-01", "TN 38 DK 0813", "Chennai", "Trichy", "", 8000, 3000, 400, 1280, 0, 0),
    ("2026-10-02", "TN 38 DK 0813", "Trichy", "Hosur", "", 10000, 4000, 500, 1400, 0, 0),
    ("2026-10-03", "TN 38 DK 0813", "Bangalore", "Thiruvanamalai to Tanjavur", "Alt Payment (7339392624)", 11700, 2000, 400, 1872, 0, 0),
    ("2026-10-05", "TN 66 AK 6635", "Coimbatore", "Srivilliputhur", "", 7500, 2000, 300, 1200, 0, 0),
    ("2026-10-05", "TN 66 AL 1485", "Chennai", "Trichy", "", 14500, 4000, 700, 2465, 0, 0),
    ("2026-10-06", "TN 66 AK 6635", "Madurai", "Karaikudi", "", 4500, 1500, 300, 720, 0, 0),
    ("2026-10-06", "TN 38 DK 0813", "Perambalur", "chennai", "", 8000, 4000, 200, 1280, 0, 0),
    ("2026-10-07", "TN 66 AK 6635", "Trichy", "Krishnagiri", "", 8000, 3500, 500, 1280, 0, 0),
    ("2026-10-07", "TN 66 AL 1485", "Trichy", "Vandavasi", "", 12000, 3000, 500, 2040, 0, 0),
    ("2026-10-08", "TN 66 AK 6635", "Bangalore", "Viralimalai", "Rajalingam AD=6000", 8500, 2000, 700, 1360, 0, 2500),
    ("2026-10-08", "TN 38 DK 0813", "Chennai", "Veppur", "", 7500, 2000, 400, 1200, 0, 0),
    ("2026-10-09", "TN 66 AK 6635", "Trichy", "Madurai", "", 4000, 2000, 300, 640, 0, 0),
    ("2026-10-09", "TN 66 AL 1485", "Chennai", "Viralimalai", "ANG Ad=10000", 13500, 4000, 1000, 2295, 0, 0),
    ("2026-10-10", "TN 66 AL 1485", "Viralimalai", "Coimbatore", "Mega AD=7000", 9000, 3000, 300, 1530, 0, 0),
    ("2026-10-10", "TN 38 DK 0813", "Sethiyathope", "Coimbatore", "", 8000, 3000, 400, 1280, 0, 0),
    ("2026-10-12", "TN 66 AL 1485", "Coimbatore", "Viralimalai", "", 8000, 2999, 300, 1360, 0, 0),
    ("2026-10-13", "TN 66 AK 6635", "Coimbatore", "Trichy", "", 5000, 2000, 300, 800, 0, 0),
    ("2026-10-13", "TN 66 AL 1485", "", "", "ADBLUE", 0, 0, 0, 0, 1800, 0),
    ("2026-10-13", "TN 38 DK 0813", "Coimbatore", "Tumkur", "", 9000, 3500, 500, 1440, 0, 0),
    ("2026-10-14", "TN 66 AL 1485", "Trichy", "Coimbatore", "", 8000, 5000, 500, 1360, 0, 0),
    ("2026-10-15", "TN 66 AK 6635", "Trichy", "Madathikulam", "", 5500, 1500, 300, 880, 0, 0),
    ("2026-10-15", "TN 66 AL 1485", "Coimbatore", "Viralimalai", "Rajalingam Ad =6000", 8500, 5000, 300, 1445, 0, 0),
    ("2026-10-15", "TN 38 DK 0813", "Bangalore", "Devakottai", "ACCIDENT", 10000, 4000, 500, 0, 32000, 0),
    ("2026-10-15", "TN 66 AL 1485", "Viralimalai", "Coimbatore", "Rajalingam AD=2000 Diesel =5000", 8000, 5000, 300, 1360, 0, 0),
    ("2026-10-17", "TN 38 DK 0813", "Karaikudi", "Pollachi", "", 5500, 2000, 200, 0, 0, 0),
    ("2026-10-18", "TN 66 AL 1485", "Coimbatore", "Viralimalai", "ANG AD= 2000", 8500, 2000, 300, 1360, 0, 0),
    ("2026-10-20", "TN 66 AK 6635", "Coimbatore", "Trichy", "", 5500, 1500, 300, 880, 0, 0),
    ("2026-10-21", "TN 66 AL 1485", "Pudukottai", "Mangalam", "ANG ad=5000", 8100, 5000, 500, 1360, 0, 0),
    ("2026-10-21", "TN 38 DK 0813", "Coimbatore", "Viralimalai", "ANG   (Nagaraj Driver)", 5500, 3000, 500, 880, 0, 0),
    ("2026-10-22", "TN 66 AK 6635", "Trichy", "Coimbatore", "", 6500, 1900, 100, 0, 0, 0),
    ("2026-10-22", "TN 66 AK 6635", "Coimbatore", "Manapparai", "", 5200, 2000, 200, 0, 0, 500),
    ("2026-10-23", "TN 38 DK 0813", "Viralimalai", "Hosur", "ANG ad=5000", 6500, 3000, 300, 0, 0, 0),
    ("2026-10-24", "TN 38 DK 0813", "Hosur", "Viralimalai", "", 6500, 3000, 200, 0, 0, 0),
    ("2026-10-27", "TN 38 DK 0813", "Trichy", "Dindugal", "", 5000, 2000, 0, 0, 0, 0),
    ("2026-10-31", "TN 38 DK 0813", "Coimbatore", "Trichy", "", 5000, 2000, 0, 0, 0, 0),
]

DEFAULT_DRIVERS = [
    ("Murugan R", "9842109871", "Coimbatore", "2026-09-01", None, "TN 66 AK 6635", "Vehicle 1 Primary Driver (Coimbatore - Chennai regular)"),
    ("Selvam K", "9788123456", "Tirupur", "2026-09-01", None, "TN 66 AL 1485", "Vehicle 2 Primary Driver (Textile freight)"),
    ("Karthik S", "9944567890", "Pollachi", "2026-09-01", None, "TN 38 DK 0813", "Vehicle 3 Primary Driver (Local & interstate)"),
]


def setup_database():

    conn = None
    cur = None

    try:

        conn = mysql.connector.connect(**DB_CONFIG)
        cur = conn.cursor()

        sql_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "database.sql"
        )

        with open(sql_path, "r", encoding="utf-8") as file:
            sql_script = file.read()

        # Execute database schema
        for stmt in [
            s.strip()
            for s in sql_script.split(";")
            if s.strip()
        ]:
            cur.execute(stmt)

        conn.commit()

        cur.execute(f"USE `{DB_NAME}`")

        # ==================================
        # VEHICLE LABELS
        # ==================================

        vehicle_labels = {
            "TN 66 AK 6635": "Vehicle 1 • Heavy Cargo",
            "TN 66 AL 1485": "Vehicle 2 • Freight Carrier",
            "TN 38 DK 0813": "Vehicle 3 • Express Transport",
        }

        for vnum, vlabel in vehicle_labels.items():

            cur.execute(
                """
                UPDATE vehicles
                SET vehicle_label = %s
                WHERE vehicle_number = %s
                AND (
                    vehicle_label IS NULL
                    OR vehicle_label = ''
                )
                """,
                (vlabel, vnum)
            )

        # ==================================
        # INITIAL TRIP DATA
        # ==================================

        cur.execute(
            "SELECT COUNT(*) FROM trip_expenses"
        )

        trip_count = cur.fetchone()[0]

        if trip_count == 0:

            cur.executemany(
                """
                INSERT INTO trip_expenses
                (
                    trip_date,
                    vehicle_number,
                    pickup_location,
                    drop_location,
                    description,
                    trip_amount,
                    diesel_expense,
                    toll_expense,
                    driver_salary,
                    other_expenses,
                    pending_amount
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s
                )
                """,
                INITIAL_EXCEL_TRIPS
            )

            print(
                f"Inserted {len(INITIAL_EXCEL_TRIPS)} "
                "initial trip records."
            )

        else:

            print(
                f"trip_expenses already contains "
                f"{trip_count} rows; skipping duplicate seed."
            )

        # ==================================
        # DEFAULT DRIVERS
        # ==================================

        cur.execute(
            "SELECT COUNT(*) FROM drivers"
        )

        drv_count = cur.fetchone()[0]

        if drv_count == 0:

            cur.executemany(
                """
                INSERT INTO drivers
                (
                    name,
                    phone,
                    place,
                    joining_date,
                    relieving_date,
                    vehicle_number,
                    notes
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                DEFAULT_DRIVERS
            )

            print(
                f"Inserted {len(DEFAULT_DRIVERS)} "
                "default drivers."
            )

        else:

            print(
                f"drivers already contains "
                f"{drv_count} rows; skipping duplicate seed."
            )

        conn.commit()

        print("Database setup complete.")

    except Exception:
        if conn:
            conn.rollback()
        raise

    finally:

        if cur:
            cur.close()

        if conn:
            conn.close()


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":
    setup_database()
