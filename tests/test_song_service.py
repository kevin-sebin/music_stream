from backend.services import song_service


def test_search_songs_uses_bounded_yt_dlp_requests(monkeypatch):
    observed = {}

    class FakeYoutubeDL:
        def __init__(self, options):
            observed["options"] = options

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def extract_info(self, query, download):
            observed["query"] = query
            observed["download"] = download
            return {
                "entries": [
                    {
                        "id": "track-id",
                        "title": "Track",
                        "uploader": "Artist",
                        "duration": 120,
                    }
                ]
            }

    monkeypatch.setattr(song_service.yt_dlp, "YoutubeDL", FakeYoutubeDL)

    result = song_service.search_songs("  Track  ", 5, None)

    assert observed["query"] == "ytsearch5:Track"
    assert observed["download"] is False
    assert observed["options"]["socket_timeout"] == 10
    assert observed["options"]["retries"] == 1
    assert observed["options"]["extractor_retries"] == 1
    assert result == [
        {
            "id": "track-id",
            "title": "Track",
            "artist": "Artist",
            "duration": 120,
            "youtube_id": "track-id",
            "thumbnail": "https://i.ytimg.com/vi/track-id/hqdefault.jpg",
        }
    ]
