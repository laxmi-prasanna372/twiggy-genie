
from app.database import engine
from sqlalchemy import text


SQL = """
ALTER TABLE users
ADD COLUMN IF NOT EXISTS is_email_verified BOOLEAN
NOT NULL DEFAULT FALSE;

ALTER TABLE users
ADD COLUMN IF NOT EXISTS email_verification_token_hash VARCHAR(64);

ALTER TABLE users
ADD COLUMN IF NOT EXISTS email_verification_expires_at TIMESTAMP WITH TIME ZONE;

ALTER TABLE users
ADD COLUMN IF NOT EXISTS password_reset_token_hash VARCHAR(64);

ALTER TABLE users
ADD COLUMN IF NOT EXISTS password_reset_expires_at TIMESTAMP WITH TIME ZONE;
"""


def migrate():
    with engine.begin() as connection:
        for statement in SQL.strip().split(";"):
            if statement.strip():
                connection.execute(text(statement))

    print("Authentication database migration completed!")
    print("Existing user records have been preserved.")


if __name__ == "__main__":
    migrate()
