"""Versions du schéma appliquées sous verrou de transaction PostgreSQL."""

from sqlalchemy import inspect, text

from backend.app.database import Base, engine


def migrate():
    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            conn.execute(text("SELECT pg_advisory_xact_lock(13002601)"))
        conn.execute(
            text(
                "CREATE TABLE IF NOT EXISTS schema_versions(version "
                "integer primary key, applied_at timestamp default "
                "current_timestamp)"
            )
        )
        done = set(conn.execute(text("SELECT version FROM schema_versions")).scalars())
        if 1 not in done:
            Base.metadata.create_all(conn)
            conn.execute(text("INSERT INTO schema_versions(version) VALUES(1)"))
        if 2 not in done:
            conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS applications_status_date "
                    "ON applications(status,updated)"
                )
            )
            conn.execute(
                text("CREATE INDEX IF NOT EXISTS jobs_city_status ON jobs(city,status)")
            )
            conn.execute(text("INSERT INTO schema_versions(version) VALUES(2)"))
        if 3 not in done:
            Base.metadata.create_all(conn)
            conn.execute(text("INSERT INTO schema_versions(version) VALUES(3)"))

        if 4 not in done:
            Base.metadata.create_all(conn)
            conn.execute(text("INSERT INTO schema_versions(version) VALUES(4)"))
        if 5 not in done:
            Base.metadata.create_all(conn)
            conn.execute(text("INSERT INTO schema_versions(version) VALUES(5)"))
        if 6 not in done:
            columns = {c["name"] for c in inspect(conn).get_columns("jobs")}
            if "preferred_skills" not in columns:
                conn.execute(
                    text(
                        "ALTER TABLE jobs ADD COLUMN preferred_skills JSON DEFAULT '[]'"
                    )
                )
            if "deadline" not in columns:
                conn.execute(text("ALTER TABLE jobs ADD COLUMN deadline timestamp"))
            conn.execute(text("INSERT INTO schema_versions(version) VALUES(6)"))
        if 7 not in done:
            Base.metadata.tables["application_events"].create(conn, checkfirst=True)
            conn.execute(text("INSERT INTO schema_versions(version) VALUES(7)"))
