import pytest
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer
from yarl import URL

from src.apps.core.media.streams.domain.errors import ManifestError
from src.apps.core.media.streams.domain.selection import MediaSelection
from src.apps.core.media.streams.infra.http.streams import ManifestTransfer
from src.apps.core.media.streams.infra.manifests.dash import (
    DASHManifestReader,
)
from src.shared.enums.manifests import ManifestFormat
from src.shared.enums.media import MediaKind
from src.shared.infra.http.client import PublicHTTPClient
from src.shared.infra.http.network import PublicURL
from src.shared.media.errors import MediaSourceError

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("external", [False, True])
def test_dash_segment_base_fetches_the_complete_representation(
    external: bool,
) -> None:
    init = 'sourceURL="other.mp4"' if external else 'range="0-499"'
    manifest = f"""<MPD><Period><AdaptationSet mimeType="audio/mp4">
<Representation id="one"><BaseURL>audio.mp4</BaseURL>
<SegmentBase indexRange="500-600"><Initialization {init}/></SegmentBase>
</Representation></AdaptationSet></Period></MPD>""".encode()
    reader = DASHManifestReader(PublicURL())
    url = URL("https://media.example/public/dash.mpd")
    if external:
        with pytest.raises(
            ManifestError, match="unsupported_dash_segment_base"
        ):
            reader.read(manifest, url)
    else:
        segments = reader.read(manifest, url).tracks[0].segments
        assert len(segments) == 1
        assert segments[0].url == "https://media.example/public/audio.mp4"
        assert segments[0].byte_range is None


@pytest.mark.parametrize("kind", [ManifestFormat.HLS, ManifestFormat.DASH])
async def test_streams_initialization_and_segments_in_manifest_order(
    kind: ManifestFormat,
) -> None:
    manifest = {
        ManifestFormat.HLS: """#EXTM3U
#EXT-X-VERSION:7
#EXT-X-TARGETDURATION:3
#EXT-X-MAP:URI="init"
#EXTINF:3,
b
#EXTINF:3,
a
#EXT-X-ENDLIST
""",
        ManifestFormat.DASH: """<MPD xmlns="urn:mpeg:dash:schema:mpd:2011">
 <Period><AdaptationSet mimeType="video/mp4"><Representation id="one">
  <SegmentList><Initialization sourceURL="init"/>
   <SegmentURL media="b"/><SegmentURL media="a"/>
  </SegmentList>
 </Representation></AdaptationSet></Period>
</MPD>""",
    }
    requests: list[str] = []

    async def respond(request: web.Request) -> web.Response:
        name = request.match_info["name"]
        requests.append(name)
        if name == "manifest":
            return web.Response(text=manifest[kind])
        return web.Response(body=name.encode())

    app = web.Application()
    app.router.add_get("/{name}", respond)
    async with TestServer(app) as server, ClientSession() as session:
        url = server.make_url("/manifest").with_host("localhost")
        assert url.port is not None
        client = PublicHTTPClient(session, PublicURL(frozenset({url.port})))
        transfer = ManifestTransfer(client)
        result = await transfer.inspect(str(url), kind=kind)
        assert len(result.tracks) == 1
        async with transfer.open(result.tracks[0], max_bytes=6) as data:
            assert b"".join([chunk async for chunk in data]) == b"initba"
    assert requests == ["manifest", "init", "b", "a"]


async def test_manifest_adapts_an_invalid_segment_url() -> None:
    async def playlist(_: web.Request) -> web.Response:
        return web.Response(
            text=(
                "#EXTM3U\n"
                "#EXT-X-TARGETDURATION:3\n"
                "#EXTINF:3,\n"
                "https://media.example:0/segment.mp4\n"
                "#EXT-X-ENDLIST\n"
            )
        )

    app = web.Application()
    app.router.add_get("/manifest", playlist)
    async with TestServer(app) as server, ClientSession() as session:
        url = server.make_url("/manifest").with_host("localhost")
        assert url.port is not None
        client = PublicHTTPClient(session, PublicURL(frozenset({url.port})))
        transfer = ManifestTransfer(client)
        with pytest.raises(MediaSourceError, match="^invalid_redirect$"):
            await transfer.inspect(str(url), kind=ManifestFormat.HLS)


@pytest.mark.parametrize("valid_range", [True, False])
async def test_hls_byte_ranges_are_exact(valid_range: bool) -> None:
    requested: list[str] = []
    blob = b"012345"

    async def playlist(_: web.Request) -> web.Response:
        return web.Response(
            text="""#EXTM3U
#EXT-X-VERSION:7
#EXT-X-TARGETDURATION:3
#EXT-X-MAP:URI="blob",BYTERANGE="2@0"
#EXTINF:3,
#EXT-X-BYTERANGE:3@2
blob
#EXTINF:3,
#EXT-X-BYTERANGE:1
blob
#EXT-X-ENDLIST
"""
        )

    async def segment(request: web.Request) -> web.Response:
        selected = request.headers["Range"]
        requested.append(selected)
        start, end = map(int, selected.removeprefix("bytes=").split("-"))
        content_range = (
            f"bytes {start}-{end}/{len(blob)}"
            if valid_range
            else "bytes 2-3/6"
        )
        return web.Response(
            body=blob[start : end + 1],
            status=206,
            headers={"Content-Range": content_range},
        )

    app = web.Application()
    app.router.add_get("/playlist", playlist)
    app.router.add_get("/blob", segment)
    async with TestServer(app) as server, ClientSession() as session:
        url = server.make_url("/playlist").with_host("localhost")
        assert url.port is not None
        transfer = ManifestTransfer(
            PublicHTTPClient(session, PublicURL(frozenset({url.port})))
        )
        result = await transfer.inspect(str(url), kind=ManifestFormat.HLS)
        async with transfer.open(result.tracks[0], max_bytes=6) as data:
            if valid_range:
                assert b"".join([chunk async for chunk in data]) == blob
                assert requested == ["bytes=0-1", "bytes=2-4", "bytes=5-5"]
            else:
                with pytest.raises(
                    ManifestError, match="invalid_segment_range"
                ):
                    await anext(data)
                assert requested == ["bytes=0-1"]


async def test_manifest_inspection_keeps_master_audio_and_dash_timeline() -> (
    None
):
    async def master(_: web.Request) -> web.Response:
        return web.Response(
            text="""#EXTM3U
#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="a",NAME="English",LANGUAGE="en",URI="audio?sig=a%2Bb"
#EXT-X-STREAM-INF:BANDWIDTH=1500000,RESOLUTION=1280x720,AUDIO="a"
video
#EXT-X-STREAM-INF:BANDWIDTH=450000,RESOLUTION=640x360
sd
"""
        )

    async def dash(_: web.Request) -> web.Response:
        return web.Response(
            text="""<MPD mediaPresentationDuration="PT8S">
<Period><AdaptationSet mimeType="audio/mp4">
<SegmentTemplate timescale="2" startNumber="3"
 initialization="$RepresentationID$-init"
 media="$RepresentationID$-$Number%02d$-$Time$">
 <SegmentTimeline><S d="4" r="-1"/></SegmentTimeline>
</SegmentTemplate><Representation id="audio" bandwidth="48000"/>
</AdaptationSet><AdaptationSet mimeType="video/mp4">
<Representation id="sd" width="640" height="360" bandwidth="450000">
<SegmentList><SegmentURL media="sd.mp4"/></SegmentList></Representation>
<Representation id="hd" width="1280" height="720" bandwidth="1500000">
<SegmentList><SegmentURL media="hd.mp4"/></SegmentList></Representation>
</AdaptationSet></Period></MPD>"""
        )

    app = web.Application()
    app.router.add_get("/master", master)
    app.router.add_get("/dash", dash)
    async with TestServer(app) as server, ClientSession() as session:
        base = server.make_url("/").with_host("localhost")
        assert base.port is not None
        transfer = ManifestTransfer(
            PublicHTTPClient(session, PublicURL(frozenset({base.port})))
        )
        hls = await transfer.inspect(
            str(base / "master"), kind=ManifestFormat.HLS
        )
        assert hls.variants[0].url == str(base / "video")
        assert MediaSelection.select_hls_variant(
            hls.variants, MediaKind.VIDEO, max_height=480
        ) == (str(base / "sd"), 360)
        assert (
            hls.variants[0].audio[0].url == str(base / "audio") + "?sig=a%2Bb"
        )
        mpd = await transfer.inspect(
            str(base / "dash"), kind=ManifestFormat.DASH
        )
        assert [track.resolution for track in mpd.tracks] == [None, 360, 720]
        chosen = MediaSelection.select_complete_track(
            mpd.tracks[1:], MediaKind.VIDEO, max_height=480
        )
        assert chosen.id == "sd"
        assert [entry.url for entry in mpd.tracks[0].segments] == [
            str(base / path)
            for path in (
                "audio-init",
                "audio-03-0",
                "audio-04-4",
                "audio-05-8",
                "audio-06-12",
            )
        ]
