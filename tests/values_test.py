"""Reading, Selector and Switch, their factories, and the receiver/ZoneB
objects built from them (structural capability, asserted against
ModelConfig.messages)."""

import pytest
from conftest import RecordingRio

from lyngdorf.base import CountingNumberDict
from lyngdorf.components import build_zone_b
from lyngdorf.const import Msg
from lyngdorf.exceptions import LyngdorfInvalidValueError
from lyngdorf.models import LyngdorfModel
from lyngdorf.receiver import LyngdorfReceiver
from lyngdorf.values import Reading, Selector, Switch, build_reading, build_selector

FAKE_IP = "127.0.0.1"


class TestSwitch:
    @pytest.mark.asyncio
    async def test_set_sends_and_value_follows_update(self):
        sent: list[bool] = []
        sw = Switch(sent.append)
        assert sw.value is None
        await sw.set(True)
        await sw.set(False)
        assert sent == [True, False]
        assert sw.value is None
        sw._update(True)
        assert sw.value is True


class TestReading:
    def test_value_follows_update_and_options_default_empty(self):
        r = Reading()
        assert r.value is None
        assert r.options == []
        r._update("PCM")
        assert r.value == "PCM"

    def test_options_come_from_the_vocabulary(self):
        assert Reading({0: "a", 1: "b"}).options == ["a", "b"]


class TestSelector:
    @pytest.mark.asyncio
    async def test_select_sends_index_and_unknown_raises_sending_nothing(self):
        sent: list[int] = []
        options = CountingNumberDict()
        sel = Selector(options, sent.append)
        options.add(0, "Apple TV")
        options.add(3, "Wonk")
        await sel.select("Wonk")
        assert sent == [3]
        with pytest.raises(LyngdorfInvalidValueError):
            await sel.select("Nope")
        assert sent == [3]

    def test_options_follow_the_counting_dict_as_it_fills(self):
        options = CountingNumberDict()
        sel = Selector(options, lambda i: None)
        assert sel.options == []
        options.count_callback("2", "")
        options.add(0, "a")
        assert sel.options == ["a"]
        options.add(1, "b")
        assert sel.options == ["a", "b"]


RECEIVER_ROWS = [
    ("sound_mode", Msg.AUDIO_MODE),
    ("room_perfect_position", Msg.ROOM_PERFECT_POSITION),
    ("voicing", Msg.ROOM_PERFECT_VOICING),
    ("audio_information", Msg.AUDIO_TYPE),
    ("video_information", Msg.VIDEO_TYPE),
    ("audio_input", Msg.AUDIO_IN),
    ("video_input", Msg.VIDEO_IN),
    ("streaming_source", Msg.STREAM_TYPE),
]
ZONE_B_ROWS = [
    ("audio_input", Msg.ZONE_B_AUDIO_IN),
    ("streaming_source", Msg.ZONE_B_STREAM_TYPE),
]


class TestFactories:
    @pytest.mark.parametrize("model", list(LyngdorfModel))
    @pytest.mark.parametrize("msg", [m for _, m in RECEIVER_ROWS + ZONE_B_ROWS])
    def test_build_is_none_iff_message_missing(self, model, msg):
        rio = RecordingRio(model)
        absent = msg not in model.config.messages
        assert (build_reading(rio, msg) is None) is absent
        assert (build_selector(rio, msg, lambda i: None) is None) is absent

    @pytest.mark.parametrize("model", list(LyngdorfModel))
    def test_receiver_objects_match_model_config(self, model):
        r = LyngdorfReceiver(FAKE_IP, model)
        for attr, msg in RECEIVER_ROWS:
            assert (getattr(r, attr) is None) is (
                msg not in model.config.messages
            ), attr
        assert isinstance(r.power, Switch)
        assert isinstance(r.mute, Switch)

    @pytest.mark.parametrize(
        "model", [m for m in LyngdorfModel if not m.config.has_zone_b]
    )
    def test_no_zone_b_object_without_zone_b(self, model):
        assert build_zone_b(RecordingRio(model)) is None

    @pytest.mark.parametrize("model", [m for m in LyngdorfModel if m.config.has_zone_b])
    def test_zone_b_objects_match_model_config(self, model):
        zb = build_zone_b(RecordingRio(model))
        assert zb is not None
        for attr, msg in ZONE_B_ROWS:
            assert (getattr(zb, attr) is None) is (msg not in model.config.messages)
        assert isinstance(zb.source, Selector)
        assert isinstance(zb.power, Switch)
        assert isinstance(zb.mute, Switch)

    @pytest.mark.parametrize("model", list(LyngdorfModel))
    def test_every_model_defines_source_so_it_always_exists(self, model):
        assert Msg.SOURCE in model.config.messages
        assert isinstance(LyngdorfReceiver(FAKE_IP, model).source, Selector)

    def test_anchors(self):
        mp = LyngdorfReceiver(FAKE_IP, LyngdorfModel.MP_60)
        for attr, _ in RECEIVER_ROWS:
            assert getattr(mp, attr) is not None
        tdai = LyngdorfReceiver(FAKE_IP, LyngdorfModel.TDAI_1120)
        assert tdai.sound_mode is None
        assert tdai.audio_information is None
        assert tdai.video_input is None
        assert tdai.voicing is not None
        assert LyngdorfReceiver(FAKE_IP, LyngdorfModel.TDAI_2170).source is not None

    def test_reading_options_are_the_model_vocabularies(self):
        config = LyngdorfModel.MP_60.config
        r = LyngdorfReceiver(FAKE_IP, LyngdorfModel.MP_60)
        assert r.audio_input.options == list(config.audio_inputs.values())
        assert r.video_input.options == list(config.video_inputs.values())
        assert r.streaming_source.options == list(config.stream_types.values())
        assert r.audio_information.options == []
        assert r.video_information.options == []


def _prepared(model):
    r = LyngdorfReceiver(FAKE_IP, model)
    r._register_callbacks()
    writes: list[str] = []
    r._api._writeCommand = writes.append  # type: ignore[method-assign]
    return r, writes


def _event(r, event):
    from receiver_test import _process_event

    _process_event(r, event)


MP60_EVENTS = [
    ('!SRC(1)"Playstation"', "source", "Playstation"),
    (
        '!AUDMODE(1)"Dolby Surround"',
        "sound_mode",
        "Dolby Surround",
    ),
    (
        '!RPFOC(1)"Focus 1"',
        "room_perfect_position",
        "Focus 1",
    ),
    ('!RPVOI(1)"Neutral"', "voicing", "Neutral"),
    (
        '!AUDTYPE("PCM 2.0")',
        "audio_information",
        '"PCM 2.0"',
    ),
    (
        '!VIDTYPE("4K")',
        "video_information",
        '"4K"',
    ),
    ("!AUDIN(1)", "audio_input", "HDMI"),
    ("!VIDIN(1)", "video_input", "HDMI 1"),
    ("!STREAMTYPE(1)", "streaming_source", "vTuner"),
]


class TestBehaviourMP60:
    @pytest.mark.parametrize("event,attr,expected", MP60_EVENTS)
    def test_wire_line_sets_the_expected_value(self, event, attr, expected):
        r, _ = _prepared(LyngdorfModel.MP_60)
        for table in (
            r._sources,
            r._sound_modes,
            r._room_perfect_positions,
            r._voicings,
        ):
            table.count = 2
            table.add(0, "x")
            table.add(1, "y")
        _event(r, event)
        assert getattr(r, attr).value == expected

    def test_zone_b_events(self):
        r, _ = _prepared(LyngdorfModel.MP_60)
        zb = r.zone_b
        zb._sources.count = 1
        zb._sources.add(0, "x")
        _event(r, '!ZSRC(0)"Apple TV"')
        _event(r, "!ZAUDIN(1)")
        _event(r, "!ZSTREAMTYPE(1)")
        _event(r, "!ZMUTEON")
        _event(r, "!POWERZONE2(1)")
        assert zb.source.value == "Apple TV"
        assert zb.audio_input.value == "HDMI"
        assert zb.streaming_source.value == "vTuner"
        assert zb.mute.value is True
        assert zb.power.value is True

    def test_mute_switch_on_every_family(self):
        for model, on, off in (
            (LyngdorfModel.MP_60, "!MUTEON", "!MUTEOFF"),
            (LyngdorfModel.TDAI_3400, "!MUTE(ON)", "!MUTE(OFF)"),
        ):
            r, _ = _prepared(model)
            _event(r, on)
            assert r.mute.value is True
            _event(r, off)
            assert r.mute.value is False

    @pytest.mark.asyncio
    async def test_2170_source_over_the_fixed_table(self):
        r, writes = _prepared(LyngdorfModel.TDAI_2170)
        fixed = LyngdorfModel.TDAI_2170.config.fixed_sources
        _event(r, "!SRCENABLED(0011)")
        _event(r, "!SRC(1)")
        assert r.source.options == [fixed[0], fixed[1]]
        assert r.source.value == fixed[1]
        await r.source.select(fixed[1])
        assert writes[-1] == "SRC(1)"
