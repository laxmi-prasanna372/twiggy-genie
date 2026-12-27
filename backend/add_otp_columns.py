
from sqlalchemy import text
from app.database import engine


def migrate():
    statements = [
        """
        ALTER TABLE users
        ADD COLUMN IF NOT EXISTS auth_otp_hash VARCHAR(64)
        """,
        """
        ALTER TABLE users
        ADD COLUMN IF NOT EXISTS auth_otp_purpose VARCHAR(30)
        """,
        """
        ALTER TABLE users
        ADD COLUMN IF NOT EXISTS auth_otp_expires_at TIMESTAMPTZ
        """,
        """
        ALTER TABLE users
        ADD COLUMN IF NOT EXISTS auth_otp_attempts INTEGER NOT NULL DEFAULT 0
        """,
        """
        CREATE TABLE IF NOT EXISTS pending_registrations (
            id SERIAL PRIMARY KEY,
            name VARCHAR NOT NULL,
            email VARCHAR UNIQUE NOT NULL,
            password_hash VARCHAR NOT NULL,
            city VARCHAR NOT NULL,
            address VARCHAR,
            diet VARCHAR NOT NULL DEFAULT 'veg',
            allergens JSON,
            budget INTEGER DEFAULT 500,
            otp_hash VARCHAR(64) NOT NULL,
            otp_expires_at TIMESTAMPTZ NOT NULL,
            otp_attempts INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    ]

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))

    print("OTP database migration completed!")
    print("Existing customer records preserved.")


if __name__ == "__main__":
    migrate()
