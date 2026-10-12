from src.modules.sources.domain.formats import MediaFormat, choose_formats
from src.modules.sources.domain.progress import CollectionMeter, StreamBudget


def test_ten_videos_report_collection_progress_not_current_video_percent():
    meter = CollectionMeter(
        tuple((StreamBudget("file", 100),) for _ in range(10))
    )
    meter.observe(0, "file", 50, 100)
    assert meter.snapshot().percent == 5
    meter.observe(0, "file", 100, 100)
    meter.verify(0)
    meter.observe(1, "file", 50, 100)
    assert meter.snapshot().percent == 15
    assert meter.snapshot().completed_items == 1


def test_video_stream_finishing_is_not_a_complete_video_and_audio_download():
    meter = CollectionMeter(
        ((StreamBudget("video", 100), StreamBudget("audio", 100)),)
    )
    meter.observe(0, "video", 100, 100)
    assert meter.snapshot().percent == 50
    meter.observe(0, "audio", 100, 100)
    assert meter.snapshot().percent == 99
    assert meter.snapshot().completed_items == 0
    meter.verify(0)
    assert meter.snapshot().percent == 100


def test_unknown_collection_sizes_use_explicit_item_progress():
    meter = CollectionMeter(
        tuple((StreamBudget("file", None),) for _ in range(10))
    )
    meter.verify(0)
    meter.verify(1)
    meter.observe(2, "file", 50, 100)
    snapshot = meter.snapshot()
    assert snapshot.percent == 25
    assert snapshot.basis == "items"
    assert snapshot.completed_items == 2


def test_unknown_single_file_size_does_not_invent_a_percentage():
    meter = CollectionMeter(((StreamBudget("file", None),),))
    meter.observe(0, "file", 50, None)
    assert meter.snapshot().percent is None
    assert meter.snapshot().bytes == 50


def test_discovered_unequal_sizes_do_not_change_collection_progress_basis():
    meter = CollectionMeter(
        ((StreamBudget("file", None),), (StreamBudget("file", None),))
    )
    meter.observe(0, "file", 10, 10)
    meter.verify(0)
    assert meter.snapshot().percent == 50
    meter.observe(1, "file", 100, 1000)
    assert meter.snapshot().basis == "items"
    assert meter.snapshot().percent == 55


def test_long_video_uses_a_complete_format_pair_that_fits_the_budget():
    formats = (
        MediaFormat("480", 40_000_000, 480, True, False, 5),
        MediaFormat("240", 10_000_000, 240, True, False, 3),
        MediaFormat("audio", 3_000_000, 0, False, True, 1),
    )
    assert choose_formats(formats, 20_000_000) == ("240", "audio")


def test_compatible_video_is_preferred_to_expensive_reencoding():
    formats = (
        MediaFormat("av1", 8_000_000, 480, True, False, 5),
        MediaFormat("h264", 10_000_000, 360, True, False, 3, True),
        MediaFormat("audio", 3_000_000, 0, False, True, 1),
    )
    assert choose_formats(formats, 20_000_000) == ("h264", "audio")
