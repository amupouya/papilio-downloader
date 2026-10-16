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


def test_hls_without_content_length_reports_real_fragment_progress():
    meter = CollectionMeter(((StreamBudget("audio", None),),))
    meter.observe(0, "audio", 500, None)
    meter.observe_fragments(0, "audio", 3, 10)
    assert meter.snapshot().percent == 30
    assert meter.snapshot().basis == "parts"
    meter.observe_fragments(0, "audio", 10, 10)
    assert meter.snapshot().percent == 99
    meter.verify(0)
    assert meter.snapshot().percent == 100


def test_fragment_collection_reports_whole_collection_not_current_file():
    meter = CollectionMeter(
        tuple((StreamBudget("audio", None),) for _ in range(10))
    )
    meter.verify(0)
    meter.observe_fragments(1, "audio", 5, 10)
    assert meter.snapshot().percent == 15
    assert meter.snapshot().basis == "items"


def test_extractor_hook_captures_fragment_counts(tmp_path):
    from downloader_contracts.api import TransferProgress
    from src.modules.sources.infra.progress import ExtractionProgress

    tracker = ExtractionProgress(tmp_path, [{"format_id": "hls"}], "track")
    tracker.last_write = 0
    tracker.hook(
        {
            "info_dict": {"format_id": "hls"},
            "downloaded_bytes": 100,
            "fragment_index": 2,
            "fragment_count": 8,
        }
    )
    report = TransferProgress.model_validate_json(
        (tmp_path / "progress.json").read_bytes()
    )
    assert report.percent == 22 and report.basis == "parts"


def test_media_normalization_advances_progress_after_download_stalls(tmp_path):
    from downloader_contracts.api import TransferProgress
    from src.modules.sources.infra.progress import ExtractionProgress

    tracker = ExtractionProgress(
        tmp_path, [{"format_id": "audio", "filesize": 1000}], "track"
    )
    tracker.hook(
        {
            "info_dict": {"format_id": "audio"},
            "downloaded_bytes": 900,
            "total_bytes": 1000,
        }
    )
    tracker.last_write = 0
    tracker.processing(0, 0.5)
    report = TransferProgress.model_validate_json(
        (tmp_path / "progress.json").read_bytes()
    )
    assert report.percent == 94
    tracker.last_write = 0
    tracker.processing(0, 1.0)
    report = TransferProgress.model_validate_json(
        (tmp_path / "progress.json").read_bytes()
    )
    assert report.percent == 99
    tracker.verified(0)
    report = TransferProgress.model_validate_json(
        (tmp_path / "progress.json").read_bytes()
    )
    assert report.percent == 100


def test_collection_keeps_normalization_in_whole_playlist_progress(tmp_path):
    from downloader_contracts.api import TransferProgress
    from src.modules.sources.infra.progress import ExtractionProgress

    tracker = ExtractionProgress(
        tmp_path,
        [
            {"format_id": "one", "filesize": 100},
            {"format_id": "two", "filesize": 100},
        ],
        "playlist",
    )
    tracker.hook(
        {
            "info_dict": {"format_id": "one"},
            "downloaded_bytes": 100,
            "total_bytes": 100,
        }
    )
    tracker.last_write = 0
    tracker.processing(0, 1.0)
    report = TransferProgress.model_validate_json(
        (tmp_path / "progress.json").read_bytes()
    )
    assert report.percent == 49
    assert report.completed_items == 0 and report.total_items == 2


def test_parallel_fragment_updates_cannot_remove_another_progress_tempfile(
    tmp_path, monkeypatch
):
    import threading
    import time
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import Path

    from downloader_contracts.api import TransferProgress
    from src.modules.sources.infra.progress import ExtractionProgress

    tracker = ExtractionProgress(tmp_path, [{"format_id": "hls"}], "track")
    original = Path.write_text

    def slow_write(path, *args, **kwargs):
        result = original(path, *args, **kwargs)
        if path.name == "progress.tmp":
            time.sleep(0.02)
        return result

    monkeypatch.setattr(Path, "write_text", slow_write)
    barrier = threading.Barrier(8)

    def publish(index):
        barrier.wait(timeout=3)
        tracker.hook(
            {
                "info_dict": {"format_id": "hls"},
                "downloaded_bytes": 8,
                "total_bytes": 100,
            }
        )
        tracker.publish(force=True)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(publish, range(8)))
    tracker.publish(force=True)
    report = TransferProgress.model_validate_json(
        (tmp_path / "progress.json").read_bytes()
    )
    assert report.bytes == 8 and report.completed_items == 0
    assert not (tmp_path / "progress.tmp").exists()
