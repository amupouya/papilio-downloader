import pytest

from src.modules.sources.app.spotify import SpotifyResolution
from src.modules.sources.domain.catalogue import (
    Candidate,
    Track,
    matching_tracks,
)

TRACK = Track("Never Gonna Give You Up", ("Rick Astley",), 213.573)
FULL = Candidate(
    "Rick Astley - Never Gonna Give You Up (Official Video) (4K Remaster)",
    "Rick Astley",
    213.061,
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
)


def test_matching_full_recording_preserves_its_real_source():
    assert matching_tracks(TRACK, [FULL]) == [FULL]


def test_catalogue_collaboration_credits_are_not_required_in_recording_title():
    track = Track(
        "Until I Found You (with Em Beihold) - Em Beihold Version",
        ("Stephen Sanchez", "Em Beihold"),
        176.44,
    )
    duet = Candidate(
        "Stephen Sanchez, Em Beihold - Until I Found You (Lyric Video)",
        "Stephen Sanchez",
        176,
        FULL.url,
    )
    solo = Candidate(
        "Stephen Sanchez - Until I Found You (Official Video)",
        "Stephen Sanchez",
        176,
        FULL.url,
    )
    assert matching_tracks(track, [solo, duet]) == [duet]


def test_bonus_track_credit_preserves_remix_and_featured_artist_identity():
    track = Track(
        "Save Your Tears (Remix) (with Ariana Grande) - Bonus Track",
        ("The Weeknd", "Ariana Grande"),
        191.013,
    )
    remix = Candidate(
        "The Weeknd & Ariana Grande - Save Your Tears (Remix) (Lyrics)",
        "SyrebralVibes",
        192,
        FULL.url,
    )
    from dataclasses import replace

    assert matching_tracks(
        track,
        [
            replace(remix, title="The Weeknd - Save Your Tears (Remix)"),
            replace(
                remix, title="The Weeknd & Ariana Grande - Save Your Tears"
            ),
            remix,
        ],
    ) == [remix]


def test_youtube_search_finds_full_recording_after_three_wrong_versions():
    import re

    from src.modules.sources.infra.spotify import SpotifyCatalogue

    class Client:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def extract_info(self, query, *, download):
            assert not download
            limit = int(re.fullmatch(r"ytsearch(\d+):.+", query)[1])
            assert limit <= 10
            wrong = dict(
                title="Wrong song",
                uploader="Other artist",
                duration=213,
                url=FULL.url,
            )
            full = dict(
                title=FULL.title,
                uploader=FULL.artist,
                duration=FULL.duration,
                url=FULL.url,
            )
            return {"entries": [wrong, wrong, wrong, full][:limit]}

    resolver = SpotifyResolution(
        SpotifyCatalogue(Client), allow_fallback=False
    )
    assert resolver.resolve_track(TRACK).candidates == (FULL,)


@pytest.mark.parametrize(
    "change",
    [
        {"duration": 30},
        {"duration": 180},
        {"protected": True},
        {"title": "Rick Astley - Never Gonna Give You Up (cover)"},
        {"title": "Rick Astley - Never Gonna Give You Up (remix)"},
        {"title": "Other title"},
        {"title": "Never Gonna Give You Up", "artist": "Other performer"},
    ],
)
def test_preview_wrong_version_and_wrong_artist_are_not_substituted(change):
    from dataclasses import replace

    assert matching_tracks(TRACK, [replace(FULL, **change)]) == []


def test_no_match_fails_instead_of_picking_the_first_search_result():
    class Catalogue:
        def track(self, url):
            return TRACK

        def search(self, track, source):
            return [Candidate("Wrong song", "Wrong artist", 213, FULL.url)]

    with pytest.raises(ValueError, match="matching_track_unavailable"):
        SpotifyResolution(Catalogue()).resolve(
            "https://open.spotify.com/track/test"
        )


def test_matching_youtube_track_does_not_wait_for_soundcloud_search():
    class Catalogue:
        def track(self, url):
            return TRACK

        def search(self, track, source):
            assert source == "youtube", (
                "An unnecessary fallback delays transfer"
            )
            return [FULL]

    resolution = SpotifyResolution(Catalogue()).resolve(
        "https://open.spotify.com/track/test"
    )
    assert resolution.candidates == (FULL,)


def test_server_primary_source_avoids_unnecessary_youtube_requests():
    class Catalogue:
        def search(self, track, source):
            assert source == "soundcloud"
            return [FULL]

    resolution = SpotifyResolution(
        Catalogue(), primary="soundcloud"
    ).resolve_track(TRACK)
    assert resolution.candidates == (FULL,)
    assert resolution.fallback_source == "youtube"


def test_no_primary_match_does_not_schedule_repeating_the_same_search():
    class Catalogue:
        def search(self, track, source):
            return [] if source == "soundcloud" else [FULL]

    resolution = SpotifyResolution(
        Catalogue(), primary="soundcloud"
    ).resolve_track(TRACK)
    assert resolution.candidates == (FULL,)
    assert resolution.fallback_source is None


def test_unavailable_youtube_path_is_not_probed_when_fallback_is_disabled():
    class Catalogue:
        calls = []

        def search(self, track, source):
            self.calls.append(source)
            return []

    catalogue = Catalogue()
    resolver = SpotifyResolution(
        catalogue, primary="soundcloud", allow_fallback=False
    )
    with pytest.raises(ValueError, match="matching_track_unavailable"):
        resolver.resolve_track(TRACK)
    assert catalogue.calls == ["soundcloud"]
