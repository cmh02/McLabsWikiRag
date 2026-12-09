"""Shared read-only SQLite connection setup for vector searches."""

from collections.abc import Generator
from contextlib import closing, contextmanager
from pathlib import Path

import apsw
import sqlite_vec


@contextmanager
def openVectorDatabase(path: Path) -> Generator[apsw.Connection, None, None]:
	"""Open Vector Database

	Uses APSW so extension loading works even when stdlib SQLite lacks it.

	Args:
	    path (Path): Path to an existing SQLite database.

	Yields:
	    apsw.Connection: Read-only connection with sqlite-vec loaded.

	Raises:
	    apsw.Error: The database cannot be opened or the extension cannot be loaded.
	"""
	with closing(apsw.Connection(str(path), flags=apsw.SQLITE_OPEN_READONLY)) as database:
		database.set_busy_timeout(5000)
		database.enable_load_extension(True)
		try:
			database.load_extension(sqlite_vec.loadable_path())
		finally:
			database.enable_load_extension(False)
		yield database
