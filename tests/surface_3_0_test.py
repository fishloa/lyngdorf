"""The 3.0 receiver and ZoneB surface: objects at the natural names, the 2.3
suffixed names as deprecated aliases, and the 2.x flat names gone."""

import json
import pathlib
import warnings

import pytest

import lyngdorf
from lyngdorf.const import Msg
from lyngdorf.models import LyngdorfModel
from lyngdorf.receiver import LyngdorfReceiver
from lyngdorf.values import Reading, Selector, Switch

FAKE_IP = "127.0.0.1"

RECEIVER_API = {
    "power": (Switch, None),
    "mute": (Switch, None),
    "source": (Selector, Msg.SOURCE),
    "sound_mode": (Selector, Msg.AUDIO_MODE),
    "room_perfect_position": (Selector, Msg.ROOM_PERFECT_POSITION),
    "voicing": (Selector, Msg.ROOM_PERFECT_VOICING),
    "audio_information": (Reading, Msg.AUDIO_TYPE),
    "video_information": (Reading, Msg.VIDEO_TYPE),
    "audio_input": (Reading, Msg.AUDIO_IN),
    "video_input": (Reading, Msg.VIDEO_IN),
    "streaming_source": (Reading, Msg.STREAM_TYPE),
}
ZONE_B_API = {
    "power": (Switch, None),
    "mute": (Switch, None),
    "source": (Selector, None),
    "audio_input": (Reading, Msg.ZONE_B_AUDIO_IN),
    "streaming_source": (Reading, Msg.ZONE_B_STREAM_TYPE),
}

RECEIVER_ALIASES = {
    "source_selector": "source",
    "sound_mode_selector": "sound_mode",
    "room_perfect_position_selector": "room_perfect_position",
    "voicing_selector": "voicing",
    "audio_information_reading": "audio_information",
    "video_information_reading": "video_information",
    "audio_input_reading": "audio_input",
    "video_input_reading": "video_input",
    "streaming_source_reading": "streaming_source",
}
ZONE_B_ALIASES = {
    "source_selector": "source",
    "audio_input_reading": "audio_input",
    "streaming_source_reading": "streaming_source",
}

RECEIVER_REMOVED = [
    "power_on",
    "set_power",
    "muted",
    "set_muted",
    "sources",
    "set_source",
    "sound_modes",
    "set_sound_mode",
    "room_perfect_positions",
    "set_room_perfect_position",
    "voicings",
    "set_voicing",
    "audio_inputs",
    "video_inputs",
    "stream_types",
    "max_volume",
]
ZONE_B_REMOVED = [
    "power_on",
    "set_power",
    "muted",
    "set_muted",
    "sources",
    "set_source",
]

ZONE_B_MODELS = [m for m in LyngdorfModel if m.config.has_zone_b]


def _assert_api(owner, api, messages):
    for name, (kind, msg) in api.items():
        obj = getattr(owner, name)
        if msg is None or msg in messages:
            assert type(obj) is kind, name
        else:
            assert obj is None, name


def _assert_aliases(owner, aliases):
    for old, new in aliases.items():
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            aliased = getattr(owner, old)
        assert aliased is getattr(owner, new), old
        assert [w.category for w in caught] == [DeprecationWarning], old
        message = str(caught[0].message)
        assert old in message and f"use {new}" in message and "3.1" in message, old
        assert caught[0].filename == __file__, old


class TestNaturalNames:
    @pytest.mark.parametrize("model", list(LyngdorfModel))
    def test_receiver(self, model):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            r = LyngdorfReceiver(FAKE_IP, model)
            _assert_api(r, RECEIVER_API, model.config.messages)

    @pytest.mark.parametrize("model", ZONE_B_MODELS)
    def test_zone_b(self, model):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            zone_b = LyngdorfReceiver(FAKE_IP, model).zone_b
            _assert_api(zone_b, ZONE_B_API, model.config.messages)


class TestSuffixedAliases:
    @pytest.mark.parametrize("model", list(LyngdorfModel))
    def test_receiver(self, model):
        _assert_aliases(LyngdorfReceiver(FAKE_IP, model), RECEIVER_ALIASES)

    @pytest.mark.parametrize("model", ZONE_B_MODELS)
    def test_zone_b(self, model):
        _assert_aliases(LyngdorfReceiver(FAKE_IP, model).zone_b, ZONE_B_ALIASES)


class TestRemovedNames:
    @pytest.mark.parametrize("name", RECEIVER_REMOVED)
    def test_receiver(self, name):
        assert not hasattr(LyngdorfReceiver(FAKE_IP, LyngdorfModel.MP_60), name)

    @pytest.mark.parametrize("name", ZONE_B_REMOVED)
    def test_zone_b(self, name):
        assert not hasattr(LyngdorfReceiver(FAKE_IP, LyngdorfModel.MP_60).zone_b, name)


CONTRACT = json.loads(
    (pathlib.Path(__file__).parent / "fixtures/consumer_contract_ha.json").read_text()
)


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
class TestHomeAssistantContract:
    """Every expression Home Assistant's integration evaluates on the
    receiver still resolves, so its bump to 3.0 needs no code change."""

    @pytest.mark.parametrize("path", CONTRACT["receiver_paths"])
    def test_path_resolves(self, path):
        obj = LyngdorfReceiver(FAKE_IP, LyngdorfModel.MP_60)
        for name in path.split("."):
            assert hasattr(obj, name), path
            obj = getattr(obj, name)

    @pytest.mark.parametrize("name", CONTRACT["imports"])
    def test_import_resolves(self, name):
        assert name in lyngdorf.__all__

    def test_contract_is_not_empty(self):
        assert "power.set" in CONTRACT["receiver_paths"]
