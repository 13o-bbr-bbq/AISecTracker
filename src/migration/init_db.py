"""Phase 0 migration helper: initialize the DB schema.

Run once:
    python -m src.migration.init_db
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from src.db.database import create_tables


def main() -> None:
    create_tables()
    print("Database tables created successfully.")


if __name__ == "__main__":
    main()
