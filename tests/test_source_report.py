import asyncio
from io import BytesIO
from unittest.mock import patch

import pytest
from PIL import Image

from downloader_bot.infra.reports import STYLES, render_report, report_photo
from downloader_bot.presentation import source_report_screen
from downloader_contracts.api import SourceReport, SourceUsage
from src.modules.downloads.domain.reports import percentages


def report(counts):
    return SourceReport(
        total_files=sum(counts),
        sources=[
            SourceUsage(source=name, files=count, percent_tenths=share)
            for name, count, share in zip(STYLES, counts, percentages(counts))
        ],
    )


def test_display_percentages_are_exact_and_stable():
    assert percentages((1, 1, 1)) == (334, 333, 333)
    assert percentages((0, 0)) == (0, 0)
    assert percentages((1000000, 1, 0)) == (1000, 0, 0)
    with pytest.raises(ValueError):
        percentages((-1, 2))


def test_empty_and_populated_reports_render_with_real_logos():
    empty = report((0,) * 9)
    populated = report((1, 2, 3, 4, 5, 6, 7, 8, 9))
    assert "اولین لینک" in source_report_screen(empty).text
    assert "۴۵ فایل" in source_report_screen(populated).text
    for item in (empty, populated):
        data = render_report(item)
        with Image.open(BytesIO(data)) as image:
            assert image.size == (1200, 1360)
            assert image.format == "PNG"
    assert render_report(empty) != render_report(populated)


async def test_report_rendering_does_not_block_event_loop():
    import threading

    started, finish = threading.Event(), threading.Event()

    def slow(_):
        started.set()
        assert finish.wait(2)
        return b"png"

    with patch("downloader_bot.infra.reports.render_report", slow):
        task = asyncio.create_task(report_photo(report((0,) * 9)))
        try:
            for _ in range(100):
                await asyncio.sleep(0.01)
                if started.is_set():
                    break
            assert started.is_set()
            assert not task.done()
        finally:
            finish.set()
        assert (await task).data == b"png"
