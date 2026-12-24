"""A TDAI-1120/3400 at VERB(1) announces a change in the form it answers a query.

Its manual: "Data is sent whenever any status changes. The data format is the
same as for responses to status request commands." For the current source,
RoomPerfect position and voicing that is the bare index (`!SRC(n)`, `!RP(n)`,
`!VOI(n)`), so those have to be followed, not only the name-bearing replies.
"""

import asyncio

import pytest

from lyngdorf.models import LyngdorfModel
from lyngdorf.receiver import LyngdorfReceiver

LISTS = [
    "!SRCCOUNT(2)",
    '!SRCNAME(5,"TV")',
    '!SRCNAME(8,"Spotify")',
    '!SRCNAME(5,"TV")',  # the reply to SRCNAME?: the current source
    "!RPCOUNT(2)",
    '!RPNAME(0,"Bypass")',
    '!RPNAME(9,"Global")',
    '!RPNAME(0,"Bypass")',
    "!VOICOUNT(2)",
    '!VOINAME(0,"Neutral")',
    '!VOINAME(1,"Music")',
    '!VOINAME(0,"Neutral")',
]


async def _feed(receiver, *lines):
    for line in lines:
        receiver._api._process_event(line)
        await asyncio.sleep(0)
    await asyncio.sleep(0)


@pytest.mark.asyncio
@pytest.mark.parametrize("model", [LyngdorfModel.TDAI_1120, LyngdorfModel.TDAI_3400])
@pytest.mark.parametrize(
    ("attr", "before", "pushed", "after"),
    [
        ("source", "TV", "!SRC(8)", "Spotify"),
        ("room_perfect_position", "Bypass", "!RP(9)", "Global"),
        ("voicing", "Neutral", "!VOI(1)", "Music"),
    ],
)
async def test_pushed_index_is_followed(model, attr, before, pushed, after):
    receiver = LyngdorfReceiver("127.0.0.1", model)
    receiver._register_callbacks()
    await _feed(receiver, *LISTS)
    assert getattr(receiver, attr).value == before

    seen: list[str | None] = []
    receiver.on_change(lambda: seen.append(getattr(receiver, attr).value))
    await _feed(receiver, pushed)

    assert getattr(receiver, attr).value == after
    assert seen[-1] == after


@pytest.mark.asyncio
async def test_pushed_index_with_no_known_name_is_not_left_stale():
    receiver = LyngdorfReceiver("127.0.0.1", LyngdorfModel.TDAI_1120)
    receiver._register_callbacks()
    await _feed(receiver, *LISTS)

    await _feed(receiver, "!SRC(3)")

    assert receiver.source.value is None
