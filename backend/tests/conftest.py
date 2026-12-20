import os
from pathlib import Path
from tempfile import TemporaryDirectory

# Configure the test engine before any module imports the application.
database_dir = TemporaryDirectory()
os.environ["DATABASE_URL"] = (
    "sqlite:///" + (Path(database_dir.name) / "test.db").as_posix()
)
