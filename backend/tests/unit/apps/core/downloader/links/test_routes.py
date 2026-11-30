import pytest

from src.apps.core.downloader.links.app.services.links import (
    LinkInspectionService,
)
from src.apps.core.downloader.links.domain.enums.operations import (
    LinkOperation as Op,
)
from src.apps.core.downloader.links.domain.errors import LinkError
from src.apps.core.downloader.links.infra.routes.selection import LinkRouter
from src.apps.core.downloader.links.infra.urls.parsers import (
    TextLinkParser,
    URLParser,
)
from src.settings.config import DownloadRoutingConfig
from src.shared.enums.channels import DownloadChannel as Channel
from src.shared.infra.http.network import PublicURL

pytestmark = pytest.mark.unit


class RedirectFixture:
    def __init__(self, locations: dict[str, str]) -> None:
        self.locations = locations
        self.calls: list[str] = []

    async def location(self, url: str) -> str:
        self.calls.append(url)
        return self.locations[url]


def _queries(
    redirect: RedirectFixture, routing: DownloadRoutingConfig | None = None
) -> LinkInspectionService:
    return LinkInspectionService(
        URLParser(PublicURL(), LinkRouter.hosts),
        TextLinkParser(LinkRouter.hosts),
        redirect,
        LinkRouter(),
        routing if routing is not None else DownloadRoutingConfig(),
    )


@pytest.fixture
def links() -> LinkInspectionService:
    return _queries(RedirectFixture({}))


@pytest.mark.parametrize(
    ("url", "channel", "operation", "identity"),
    [
        ("//youtu.be/jNQXAC9IVRw", Channel.YOUTUBE, Op.VIDEO, "jNQXAC9IVRw"),
        (
            "https://youtube.com/watch_popup?v=jNQXAC9IVRw",
            Channel.YOUTUBE,
            Op.VIDEO,
            "jNQXAC9IVRw",
        ),
        (
            "https://youtube.googleapis.com/e/jNQXAC9IVRw",
            Channel.YOUTUBE,
            Op.VIDEO,
            "jNQXAC9IVRw",
        ),
        (
            "https://www.youtube.com/?v=jNQXAC9IVRw",
            Channel.YOUTUBE,
            Op.VIDEO,
            "jNQXAC9IVRw",
        ),
        (
            "https://www.tiktok.com/embed/video/6718335390845095173",
            Channel.TIKTOK,
            Op.VIDEO_SHARE,
            "6718335390845095173",
        ),
        (
            "https://api.pinterest.com/url_shortener/2bUVPWy/redirect/",
            Channel.PINTEREST,
            Op.SHORT_LINK,
            "2bUVPWy",
        ),
        (
            "https://mobile.x.com/NASA/status/2041557036274475228",
            Channel.X,
            Op.POST,
            "2041557036274475228",
        ),
        (
            "https://platform.twitter.com/embed/Tweet.html?id=2041557036274475228",
            Channel.X,
            Op.POST,
            "2041557036274475228",
        ),
        (
            "https://w.soundcloud.com/player/?url=https%3A%2F%2Fsoundcloud.com%2Fthe80m%2Fthe-following",
            Channel.SOUNDCLOUD,
            Op.TRACK,
            "the-following",
        ),
        (
            "https://w.soundcloud.com/player/?url=https%3A//api.soundcloud.com/tracks/56161380",
            Channel.SOUNDCLOUD,
            Op.TRACK,
            "56161380",
        ),
        (
            "https://w.soundcloud.com/player/?url=https%3A//api.soundcloud.com/playlists/4110309",
            Channel.SOUNDCLOUD,
            Op.SET,
            "4110309",
        ),
    ],
)
def test_provider_link_aliases(
    links: LinkInspectionService,
    url: str,
    channel: Channel,
    operation: Op,
    identity: str,
) -> None:
    target = links.resolve(url)
    assert (target.channel, target.operation, target.identity) == (
        channel,
        operation,
        identity,
    )
    assert links.resolve(target.url) == target


def test_scan_recognizes_copied_and_wrapped_links(
    links: LinkInspectionService,
) -> None:
    text = (
        "«//youtu.be/jNQXAC9IVRw»، سپس \u2068youtu.be/evDhdIVfzXY\u2069. "
        "https://example.org/file?sig=a%2Fb+Z!"
    )
    first, second, signed = links.scan(text)
    assert first.offset == text.index("//")
    assert first.target and first.target.identity == "jNQXAC9IVRw"
    assert second.target and second.target.identity == "evDhdIVfzXY"
    assert (
        signed.target
        and signed.target.url == "https://example.org/file?sig=a%2Fb+Z!"
    )


def test_scan_trims_english_sentence_punctuation(
    links: LinkInspectionService,
) -> None:
    first, second = links.scan(
        "See youtu.be/jNQXAC9IVRw. Next (bit.ly/abc), thanks."
    )
    assert first.target and first.target.identity == "jNQXAC9IVRw"
    assert second.target and second.target.identity == "abc"


async def test_provider_short_link_can_cross_neutral_shortener() -> None:
    source = "https://spotify.link/example1"
    intermediate = "https://t.co/music"
    destination = "https://open.spotify.com/track/6qYkmqFsXbj8CQjAdbYz07"
    redirects = RedirectFixture(
        {source: intermediate, intermediate: destination}
    )
    target = await _queries(redirects).resolve_final(source)
    assert target.channel is Channel.SPOTIFY
    assert target.operation is Op.TRACK
    assert redirects.calls == [source, intermediate]


async def test_neutral_link_keeps_provider_once_encountered() -> None:
    start = "https://t.co/start"
    source = "https://spotify.link/example1"
    destination = "https://bit.ly/other"
    redirects = RedirectFixture(
        {
            start: source,
            source: destination,
            destination: "https://youtu.be/jNQXAC9IVRw",
        }
    )
    with pytest.raises(LinkError, match="unexpected_short_link_destination"):
        await _queries(redirects).resolve_final(start)
    assert redirects.calls == [start, source, destination]


@pytest.mark.parametrize(
    "target",
    [
        "https%3A%2F%2Fexample.org%2Ftrack%2F1",
        "https%3A%2F%2Ftrusted%40api.soundcloud.com%2Ftracks%2F42",
        "https%3A%2F%2Fw.soundcloud.com%2Fplayer%2F",
    ],
)
def test_soundcloud_embed_stays_on_its_media_hosts(
    links: LinkInspectionService,
    target: str,
) -> None:
    with pytest.raises(LinkError):
        links.resolve(f"https://w.soundcloud.com/player/?url={target}")


@pytest.mark.parametrize("host", ["is.gd", "v.gd", "ow.ly", "buff.ly"])
def test_generic_short_hosts_are_recognized_in_messages(
    links: LinkInspectionService, host: str
) -> None:
    (match,) = links.scan(f"Shared: {host}/OpenCode")
    assert match.target and match.target.channel is Channel.PH
    assert match.target.operation is Op.REDIRECT
    assert match.target.identity == "OpenCode"


async def test_threads_share_uses_the_redirected_post_code() -> None:
    share = "https://www.threads.com/share/_srJIVx6G"
    post = "https://www.threads.com/@hunterreesepena/post/Dbrbb0Ujh2w"
    redirects = RedirectFixture({share: post})
    service = _queries(redirects)
    opaque = service.resolve("threads.net/share/_srJIVx6G/")
    assert opaque.operation is Op.REDIRECT
    result = await service.resolve_final(opaque.url)
    assert result.channel is Channel.THREADS
    assert result.operation is Op.POST
    assert result.identity == "Dbrbb0Ujh2w"
    assert redirects.calls == [share]


def test_copied_html_embed_attributes_keep_query_parameters(
    links: LinkInspectionService,
) -> None:
    (match,) = links.scan(
        '<iframe src="https://youtube.com/watch_popup?feature=share&amp;v=jNQXAC9IVRw">'
    )
    assert match.target and match.target.identity == "jNQXAC9IVRw"


@pytest.mark.parametrize(
    "url",
    [
        "https://www.threads.com/@alvinfoo/post/DJULD4lpPsY?xmt=tracking",
        "https://threads.net/@alvinfoo/post/DJULD4lpPsY/",
        "threads.com/t/DJULD4lpPsY",
        "https://www.threads.com/t/DJULD4lpPsY/embed",
        "https://www.threads.com/@alvinfoo/post/DJULD4lpPsY/media",
    ],
)
def test_threads_post_variants_use_one_canonical_target(
    links: LinkInspectionService, url: str
) -> None:
    target = links.resolve(url)
    assert target.channel.value == "threads"
    assert target.operation is Op.POST
    assert target.identity == "DJULD4lpPsY"
    assert target.url == "https://www.threads.com/t/DJULD4lpPsY"


@pytest.mark.parametrize("variant", ["m", "v", "p"])
def test_radio_short_link_keeps_its_media_path(
    links: LinkInspectionService, variant: str
) -> None:
    target = links.resolve(f"https://rj.app/{variant}/sample123")
    assert target.operation is Op.SHORT_LINK
    assert target.short_variant == variant


@pytest.mark.parametrize(
    ("url", "seed"),
    [
        ("https://m.youtube.com/playlist?list=PLExample123&si=tracking", None),
        ("https://music.youtube.com/playlist?list=OLAK5uy_example", None),
        (
            "https://www.youtube-nocookie.com/embed/videoseries?list=PLExample123",
            None,
        ),
        ("https://youtube.com/watch?list=PLExample123", None),
        ("https://youtu.be/abcdefghijk?list=RDabcdefghijk", "abcdefghijk"),
        (
            "https://youtube.com/watch?v=abcdefghijk&list=PLExample123",
            "abcdefghijk",
        ),
    ],
)
def test_youtube_playlist_aliases(
    links: LinkInspectionService, url: str, seed: str | None
) -> None:
    target = links.resolve(url)
    assert target.channel is Channel.YOUTUBE
    assert target.operation is Op.PLAYLIST
    assert target.identity == url.split("list=", 1)[1].split("&", 1)[0]
    assert target.member_id == seed


@pytest.mark.parametrize(
    ("url", "identity"),
    [
        ("https://music.youtube.com/browse/VLPLExample123", "PLExample123"),
        ("https://music.youtube.com/browse/MPREExample123", "MPREExample123"),
        (
            "https://www.youtube.com/attribution_link?u=%2Fwatch%3Flist%3DPLExample123",
            "PLExample123",
        ),
        (
            "https://www.youtube.com/embed/abcdefghijk?list=PLExample123",
            "PLExample123",
        ),
        (
            "https://www.youtube.com/shorts/abcdefghijk?list=PLExample123",
            "PLExample123",
        ),
    ],
)
def test_youtube_playlist_links_with_alternative_paths(
    links: LinkInspectionService, url: str, identity: str
) -> None:
    target = links.resolve(url)
    assert target.operation is Op.PLAYLIST
    assert target.identity == identity


@pytest.mark.parametrize(
    "url",
    [
        "https://www.tiktok.com/@creator/photo/7684712891978665249",
        "https://m.tiktok.com/@creator/photo/7684712891978665249?_r=1",
        "https://www.tiktok.com/share/photo/7684712891978665249",
        "https://www.tiktok.com/@/photo/7684712891978665249",
    ],
)
def test_tiktok_photo_formats(links: LinkInspectionService, url: str) -> None:
    target = links.resolve(url)
    assert target.channel is Channel.TIKTOK
    assert target.operation is Op.PHOTO
    assert target.identity == "7684712891978665249"


@pytest.mark.parametrize(
    "url",
    [
        "https://www.tiktok.com/player/v1/6718335390845095173?controls=0",
        "https://www.tiktok.com/@/video/6718335390845095173",
        "https://www.tiktok.com/embed/v2/6718335390845095173",
    ],
)
def test_tiktok_aliases_without_creator(
    links: LinkInspectionService, url: str
) -> None:
    target = links.resolve(url)
    assert target.channel is Channel.TIKTOK
    assert target.operation is Op.VIDEO_SHARE
    assert target.identity == "6718335390845095173"
    assert target.owner is None


def test_tiktok_share_with_an_opaque_creator_alias(
    links: LinkInspectionService,
) -> None:
    target = links.resolve(
        "https://www.tiktok.com/@MS4wLjABAAAATh8Vewkn0LYM7Fo03iec3qKdeCUOcBIouRk1mkiag6h3o_pQu_dUXvZ2EZlGST7_/video/7042692929109986561"
    )
    assert target.channel is Channel.TIKTOK
    assert target.operation is Op.VIDEO_SHARE
    assert target.identity == "7042692929109986561"
    assert target.owner is None


async def test_tiktok_short_link_resolves_to_the_photo_route() -> None:
    share = "https://vt.tiktok.com/sample123/"
    photo = "https://www.tiktok.com/@/photo/7684712891978665249"
    redirects = RedirectFixture({share: photo})
    target = await _queries(redirects).resolve_final(share)
    assert redirects.calls == [share]
    assert target.channel is Channel.TIKTOK
    assert target.operation is Op.PHOTO
    assert target.identity == "7684712891978665249"


async def test_tiktok_short_link_cannot_fall_back_to_generic_source() -> None:
    share = "https://vm.tiktok.com/sample123/"
    redirects = RedirectFixture({share: "https://example.com/media.mp4"})
    with pytest.raises(LinkError, match="unexpected_short_link_destination"):
        await _queries(redirects).resolve_final(share)


async def test_tiktok_short_link_to_homepage_is_unavailable() -> None:
    share = "https://vm.tiktok.com/sample123/"
    redirects = RedirectFixture({share: "https://www.tiktok.com/?_r=1"})
    with pytest.raises(LinkError, match="short_link_unavailable"):
        await _queries(redirects).resolve_final(share)


@pytest.mark.parametrize(
    ("url", "channel", "operation", "identity"),
    [
        (
            "https://youtu.be/jNQXAC9IVRw?t=2",
            Channel.YOUTUBE,
            Op.VIDEO,
            "jNQXAC9IVRw",
        ),
        (
            "youtube.com/watch?v=jNQXAC9IVRw",
            Channel.YOUTUBE,
            Op.VIDEO,
            "jNQXAC9IVRw",
        ),
        (
            "https://music.youtube.com/watch?v=jNQXAC9IVRw",
            Channel.YOUTUBE,
            Op.VIDEO,
            "jNQXAC9IVRw",
        ),
        (
            "https://www.youtube-nocookie.com/embed/jNQXAC9IVRw",
            Channel.YOUTUBE,
            Op.VIDEO,
            "jNQXAC9IVRw",
        ),
        (
            "https://youtube.com/shorts/evDhdIVfzXY?feature=share",
            Channel.YOUTUBE,
            Op.SHORTS,
            "evDhdIVfzXY",
        ),
        (
            "https://youtube.com/results?search_query=علم+داده",
            Channel.YOUTUBE,
            Op.SEARCH,
            "علم داده",
        ),
        (
            "https://instagram.com/nasa/p/DfkkknjD6vm/?img_index=2",
            Channel.INSTAGRAM,
            Op.POST,
            "DfkkknjD6vm",
        ),
        (
            "https://instagram.com/share/p/BAKO-f_Mje",
            Channel.INSTAGRAM,
            Op.SHARED_POST,
            "BAKO-f_Mje",
        ),
        (
            "https://instagram.com/share/reel/BAKKjyVovY/",
            Channel.INSTAGRAM,
            Op.SHARED_REEL,
            "BAKKjyVovY",
        ),
        (
            "https://instagram.com/share/BAKKjyVovY/",
            Channel.INSTAGRAM,
            Op.REDIRECT,
            "BAKKjyVovY",
        ),
        (
            "https://instagram.com/nasa/reels/Dd1gQBsCWE8",
            Channel.INSTAGRAM,
            Op.REEL,
            "Dd1gQBsCWE8",
        ),
        (
            "https://instagram.com/stories/nasa/314159/",
            Channel.INSTAGRAM,
            Op.STORY,
            "nasa",
        ),
        (
            "https://instagram.com/s/aGlnaGxpZ2h0OjEyMzQ?story_media_id=314159",
            Channel.INSTAGRAM,
            Op.HIGHLIGHT,
            "1234",
        ),
        (
            "https://mobile.twitter.com/NASA/status/2041557036274475228/photo/1",
            Channel.X,
            Op.POST,
            "2041557036274475228",
        ),
        (
            "https://fxtwitter.com/NASA/status/2041557036274475228",
            Channel.X,
            Op.POST,
            "2041557036274475228",
        ),
        (
            "https://x.com/i/spaces/1OwxWwQOPlNxQ",
            Channel.X,
            Op.SPACE,
            "1OwxWwQOPlNxQ",
        ),
        (
            "https://jp.pinterest.com/pin/858146904010573850/sent/",
            Channel.PINTEREST,
            Op.PIN,
            "858146904010573850",
        ),
        (
            "https://pin.it/example1",
            Channel.PINTEREST,
            Op.SHORT_LINK,
            "example1",
        ),
        (
            "https://pinterest.com/search/pins/?q=space",
            Channel.PINTEREST,
            Op.SEARCH,
            "space",
        ),
        (
            "https://m.soundcloud.com/the80m/the-following",
            Channel.SOUNDCLOUD,
            Op.TRACK,
            "the-following",
        ),
        (
            "https://soundcloud.com/leviryan/sets/out-of-spite",
            Channel.SOUNDCLOUD,
            Op.SET,
            "out-of-spite",
        ),
        (
            "https://on.soundcloud.com/example1",
            Channel.SOUNDCLOUD,
            Op.SHORT_LINK,
            "example1",
        ),
        (
            "https://open.spotify.com/intl-de/track/6qYkmqFsXbj8CQjAdbYz07",
            Channel.SPOTIFY,
            Op.TRACK,
            "6qYkmqFsXbj8CQjAdbYz07",
        ),
        (
            "spotify:album:1TxugxG4Kf7ooZM8BcV9gq",
            Channel.SPOTIFY,
            Op.ALBUM,
            "1TxugxG4Kf7ooZM8BcV9gq",
        ),
        (
            "https://open.spotify.com/embed/playlist/37i9dQZF1DXcBWIGoYBM5M",
            Channel.SPOTIFY,
            Op.PLAYLIST,
            "37i9dQZF1DXcBWIGoYBM5M",
        ),
        (
            "http://open.spotify.com/user/stichzion/playlist/5Tw6qDFCrWSYUyOYTV35Jv",
            Channel.SPOTIFY,
            Op.PLAYLIST,
            "5Tw6qDFCrWSYUyOYTV35Jv",
        ),
        (
            "https://open.spotify.com/embed?uri=spotify%3Aalbum%3A36lJLPoPPOKNFddTAcirnc",
            Channel.SPOTIFY,
            Op.ALBUM,
            "36lJLPoPPOKNFddTAcirnc",
        ),
        (
            "https://spotify.link/example1",
            Channel.SPOTIFY,
            Op.REDIRECT,
            "example1",
        ),
        (
            "https://www.tiktok.com/share/video/7668090902816017671/",
            Channel.TIKTOK,
            Op.VIDEO_SHARE,
            "7668090902816017671",
        ),
        (
            "https://www.tiktok.com/@leenabhushan/video/6748451240264420610",
            Channel.TIKTOK,
            Op.VIDEO,
            "6748451240264420610",
        ),
        (
            "https://vm.tiktok.com/ZTR45GpSF/",
            Channel.TIKTOK,
            Op.REDIRECT,
            "ZTR45GpSF",
        ),
        (
            "https://www.tiktok.com/t/ZTRC5xgJp",
            Channel.TIKTOK,
            Op.REDIRECT,
            "ZTRC5xgJp",
        ),
        (
            "https://radiojavan.com/mp3s/mp3/Omid-Hajili-Boro-Boro",
            Channel.RADIOJAVAN,
            Op.SONG,
            "Omid-Hajili-Boro-Boro",
        ),
        (
            "https://play.radiojavan.com/video/arash-boro-boro",
            Channel.RADIOJAVAN,
            Op.VIDEO,
            "arash-boro-boro",
        ),
        (
            "https://play.radiojavan.com/podcast/dance-station-41",
            Channel.RADIOJAVAN,
            Op.PODCAST,
            "dance-station-41",
        ),
        (
            "https://play.radiojavan.com/playlist/mp3/0fe2abb66539",
            Channel.RADIOJAVAN,
            Op.PLAYLIST,
            "0fe2abb66539",
        ),
        (
            "https://rj.app/m/zE1g57yl",
            Channel.RADIOJAVAN,
            Op.SHORT_LINK,
            "zE1g57yl",
        ),
        (
            "https://example.org/file?sig=test%2Fvalue",
            Channel.PH,
            Op.PROBE,
            None,
        ),
        ("https://example.org/replay.m3u8", Channel.PH, Op.HLS, None),
        ("https://example.org/replay.mpd", Channel.PH, Op.DASH, None),
    ],
)
def test_route(
    links: LinkInspectionService,
    url: str,
    channel: Channel,
    operation: Op,
    identity: str | None,
) -> None:
    target = links.resolve(url)
    assert (target.channel, target.operation, target.identity) == (
        channel,
        operation,
        identity,
    )


@pytest.mark.parametrize(
    "url",
    [
        "https://localhost/video.mp4",
        "https://127.0.0.1/video.mp4",
        "https://[::ffff:192.168.1.2]/a",
        "https://trusted@example.org/abc",
        "https://youtube.com/watch?v=jNQXAC9IVRw&v=evDhdIVfzXY",
        "https://www.instagram.com/stories%2fnasa/314159/",
        "https://www.instagram.com/reels/audio/1234/",
        "https://open.spotify.com/search/Artemis",
    ],
)
def test_unsupported_or_unsafe_links_do_not_fall_back(
    links: LinkInspectionService, url: str
) -> None:
    with pytest.raises(LinkError):
        links.resolve(url)


def test_scan_keeps_order_and_error(links: LinkInspectionService) -> None:
    text = (
        "ورودی (youtu.be/jNQXAC9IVRw)، "
        "https://localhost/secret "
        "spotify:track:6qYkmqFsXbj8CQjAdbYz07"
    )
    # Persian punctuation is a text boundary, not a media identity.
    first, invalid, last = links.scan(text)
    assert first.target and first.target.identity == "jNQXAC9IVRw"
    assert first.offset == text.index("youtu.be")
    assert invalid.error == "unsafe_destination"
    assert last.target and last.target.operation is Op.TRACK


async def test_opaque_links_follow_only_redirect_hops() -> None:
    source = "https://t.co/a"
    intermediate = "https://bit.ly/b"
    destination = "https://youtube.com/watch?v=jNQXAC9IVRw"
    redirect = RedirectFixture(
        {source: intermediate, intermediate: destination}
    )
    links = _queries(redirect)
    result = await links.resolve_final(source)
    assert result.operation is Op.VIDEO
    assert result.identity == "jNQXAC9IVRw"
    assert redirect.calls == [source, intermediate]


async def test_redirect_cycle_and_source_mismatch_are_distinct() -> None:
    a, b = "https://t.co/a", "https://bit.ly/b"
    source = "https://spotify.link/example1"
    redirect = RedirectFixture({a: b, b: a, source: "https://example.org/"})
    links = _queries(redirect)
    with pytest.raises(LinkError, match="short_link_cycle"):
        await links.resolve_final(a)
    with pytest.raises(LinkError, match="unexpected_short_link_destination"):
        await links.resolve_final(source)


async def test_fragment_only_redirect_is_a_cycle() -> None:
    source = "https://t.co/a"
    redirect = RedirectFixture({source: f"{source}#other"})
    with pytest.raises(LinkError, match="short_link_cycle"):
        await _queries(redirect).resolve_final(source)
    assert redirect.calls == [source]


async def test_stops_before_following_more_than_configured_hops() -> None:
    source = "https://t.co/a"
    intermediate = "https://bit.ly/b"
    redirect = RedirectFixture({source: intermediate})
    links = _queries(redirect, DownloadRoutingConfig(opaque_redirects=1))

    with pytest.raises(LinkError, match="short_link_redirect_limit"):
        await links.resolve_final(source)
    assert redirect.calls == [source]
