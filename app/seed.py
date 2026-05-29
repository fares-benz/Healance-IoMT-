"""
─── Database Seeder ────────────────────────────────────────────────────────────
Seeds the database with demo data on first startup:
  • Demo user account (demo@healance.io / demo1234)
  • 7 days of simulated IoT sensor readings
"""

import random
from datetime import datetime, timedelta, timezone

from app.database import SessionLocal
from app.models.user import User, UserRole
from app.models.sensor_data import SensorData
from app.services.auth_service import hash_password


def seed_database():
    """
    Populate the database with demo data if empty.
    Called automatically on application startup.
    """
    db = SessionLocal()
    try:
        # Skip if data already exists
        if db.query(User).first() is not None:
            print("[OK] Database already seeded - skipping.")
            return

        print("[*] Seeding database with demo data...")

        # ── Create demo user ──────────────────────────────────────────────────
        demo_user = User(
            id="u_demo",
            full_name="Dr. Sarah Mitchell",
            email="demo@healance.io",
            hashed_password=hash_password("demo1234"),
            role=UserRole.DOCTOR,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(demo_user)

        # ── Create a second test user ─────────────────────────────────────────
        nurse_user = User(
            id="u_nurse01",
            full_name="Emily Chen",
            email="emily@healance.io",
            hashed_password=hash_password("nurse1234"),
            role=UserRole.NURSE,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(nurse_user)

        # ── Generate 7 days of sensor data ────────────────────────────────────
        now = datetime.now(timezone.utc)
        random.seed(42)  # Reproducible data

        readings = []
        for day_offset in range(7):
            day = now - timedelta(days=6 - day_offset)
            # 24 readings per day (one per hour)
            for hour in range(24):
                ts = day.replace(hour=hour, minute=random.randint(0, 59), second=0, microsecond=0)
                # Simulate realistic physiological data
                base_hr = 72 + random.gauss(0, 8)
                if 8 <= hour <= 12:
                    base_hr += random.uniform(5, 20)  # Higher during active hours
                if 0 <= hour <= 5:
                    base_hr -= random.uniform(5, 10)  # Lower during sleep

                base_temp = 36.6 + random.gauss(0, 0.3)
                base_spo2 = 97.5 + random.gauss(0, 1)
                humidity = 40 + random.uniform(0, 25)

                if hour < 6:
                    activity = "Low"
                elif hour < 9:
                    activity = random.choice(["Moderate", "High"])
                elif hour < 22:
                    activity = random.choice(["Low", "Moderate", "High"])
                else:
                    activity = "Low"

                # Add occasional stress/anomaly events
                if day_offset == 4 and 14 <= hour <= 15:
                    base_hr = random.uniform(115, 135)  # Stress event
                    base_temp = random.uniform(37.5, 38.2)

                readings.append(SensorData(
                    user_id="u_demo",
                    device_id="SHG-2024-001",
                    heart_rate=round(max(45, min(160, base_hr)), 1),
                    temperature=round(max(35.5, min(39.5, base_temp)), 1),
                    spo2=round(max(90, min(100, base_spo2)), 1),
                    humidity=round(humidity, 1),
                    activity=activity,
                    latitude=36.7525 + random.uniform(-0.005, 0.005),
                    longitude=3.0420 + random.uniform(-0.005, 0.005),
                    recorded_at=ts,
                    received_at=ts + timedelta(seconds=random.randint(1, 30)),
                ))

        db.add_all(readings)
        db.commit()
        print(f"[OK] Seeded {len(readings)} sensor readings for demo user.")
        print("  -> Login: demo@healance.io / demo1234")

    except Exception as e:
        db.rollback()
        print(f"[ERROR] Seeding failed: {e}")
    finally:
        db.close()
