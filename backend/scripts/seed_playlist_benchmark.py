import argparse
import os
from itertools import islice
from pathlib import Path
from typing import Iterator

from dotenv import load_dotenv
from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import Connection, URL
from sqlalchemy.sql.schema import Table

from backend.db.base import Base
from backend.models.playlist import playlists
from backend.models.playlist_song import playlist_songs
from backend.models.song import songs
from backend.models.users import users


ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / "backend" / ".env")
load_dotenv(ROOT / ".env")


def _chunks(
    rows: Iterator[dict[str, object]], size: int
) -> Iterator[list[dict[str, object]]]:
    while batch := list(islice(rows, size)):
        yield batch


def _insert_in_batches(
    connection: Connection,
    table: Table,
    rows: Iterator[dict[str, object]],
) -> None:
    for batch in _chunks(rows, 5_000):
        connection.execute(table.insert(), batch)


def _get_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Seed an empty, dedicated MySQL database with playlist benchmark data."
    )
    parser.add_argument("--database", required=True, help="Existing benchmark database name.")
    parser.add_argument("--users", type=int, default=1_000)
    parser.add_argument("--playlists", type=int, default=20_000)
    parser.add_argument("--songs-per-playlist", type=int, default=10)
    parser.add_argument("--songs", type=int, default=20_000, help="Number of distinct song rows.")
    args = parser.parse_args()

    if (
        args.users <= 0
        or args.playlists <= 0
        or args.songs_per_playlist <= 0
        or args.songs <= 0
    ):
        parser.error("--users, --playlists, --songs-per-playlist, and --songs must be positive.")
    if args.songs < args.songs_per_playlist:
        parser.error("--songs must be at least --songs-per-playlist.")

    app_database = os.getenv("MYSQL_DB")
    if not app_database:
        parser.error("MYSQL_DB must identify the app database for the safety check.")
    if args.database.casefold() == app_database.casefold():
        parser.error("--database must not be the app database named by MYSQL_DB.")

    return args


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def main() -> None:
    args = _get_args()
    engine = create_engine(
        URL.create(
            drivername="mysql+pymysql",
            username=_required_env("MYSQL_USER"),
            password=_required_env("MYSQL_PASSWORD"),
            host=_required_env("MYSQL_HOST"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            database=args.database,
        )
    )

    try:
        Base.metadata.create_all(bind=engine)
        benchmark_tables = (
            users.__table__,
            playlists.__table__,
            songs.__table__,
            playlist_songs.__table__,
        )
        with engine.connect() as connection:
            populated = [
                table.name
                for table in benchmark_tables
                if connection.execute(
                    select(func.count()).select_from(table)
                ).scalar_one()
            ]
        if populated:
            raise RuntimeError(
                "Refusing to seed a non-empty benchmark database. "
                f"Rows already exist in: {', '.join(populated)}"
            )

        link_count = args.playlists * args.songs_per_playlist
        with engine.begin() as connection:
            _insert_in_batches(
                connection,
                users.__table__,
                (
                    {
                        "uid": uid,
                        "google_id": f"benchmark-seed-user-{uid:05d}",
                        "email": f"benchmark-seed-user-{uid:05d}@example.invalid",
                        "name": f"Benchmark User {uid:05d}",
                    }
                    for uid in range(1, args.users + 1)
                ),
            )
            _insert_in_batches(
                connection,
                playlists.__table__,
                (
                    {
                        "_pid": pid,
                        "user_id": (pid - 1) % args.users + 1,
                        "name": f"Benchmark Playlist {pid:05d}",
                        "img": "",
                        "genre": "Benchmark",
                    }
                    for pid in range(1, args.playlists + 1)
                ),
            )
            _insert_in_batches(
                connection,
                songs.__table__,
                (
                    {
                        "_sid": sid,
                        "name": f"Benchmark Track {sid:05d}",
                        "url": f"benchmark-track-{sid:08d}",
                        "artist": f"Benchmark Artist {sid % 100:03d}",
                        "duration": "180",
                        "img": "",
                    }
                    for sid in range(1, args.songs + 1)
                ),
            )
            _insert_in_batches(
                connection,
                playlist_songs.__table__,
                (
                    {
                        "_pid": pid,
                        "_sid": ((pid - 1) * args.songs_per_playlist + offset)
                        % args.songs
                        + 1,
                    }
                    for pid in range(1, args.playlists + 1)
                    for offset in range(args.songs_per_playlist)
                ),
            )

        print(
            f"Seeded {args.users} users, {args.playlists} playlists, "
            f"{args.songs} songs, and "
            f"{link_count} playlist-song links in database {args.database!r}."
        )
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
