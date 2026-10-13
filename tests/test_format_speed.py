from src.modules.sources.domain.formats import MediaFormat, choose_formats


def test_video_prefers_native_aac_without_lowering_resolution():
    formats = (
        MediaFormat("video", 100, 480, True, False, 0, True),
        MediaFormat("aac", 20, 0, False, True, 1, audio_ready=True),
        MediaFormat("opus", 20, 0, False, True, 2),
    )
    assert choose_formats(formats, 200) == ("video", "aac")


def test_audio_only_keeps_existing_quality_preference():
    formats = (
        MediaFormat("aac", 20, 0, False, True, 1, audio_ready=True),
        MediaFormat("opus", 20, 0, False, True, 2),
    )
    assert choose_formats(formats, 200) == ("opus",)


def test_compatible_audio_cannot_bypass_byte_budget():
    formats = (
        MediaFormat("video", 100, 480, True, False, 0, True),
        MediaFormat("aac", 100, 0, False, True, 1, audio_ready=True),
        MediaFormat("opus", 20, 0, False, True, 2),
    )
    assert choose_formats(formats, 150) == ("video", "opus")
