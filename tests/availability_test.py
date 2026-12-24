"""A lost link must show in `connected`, and callers must be told.

`connected` used to report only that `async_connect` had been called, so it
stayed True after the device dropped off the network. Home Assistant drives
entity availability from it, on `on_change`.
"""

import asyncio

import pytest

from lyngdorf import api as lyngdorf_api
from lyngdorf.models import LyngdorfModel
from lyngdorf.receiver import LyngdorfReceiver


async def _wait_for(condition, timeout=3.0):
    async with asyncio.timeout(timeout):
        while not condition():
            await asyncio.sleep(0.02)


@pytest.mark.asyncio
async def test_connected_follows_the_link_and_notifies(monkeypatch):
    transports = []

    class _FakeAmp(asyncio.Protocol):
        def connection_made(self, transport):
            transports.append(transport)

    loop = asyncio.get_running_loop()
    server = await loop.create_server(_FakeAmp, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    monkeypatch.setattr(lyngdorf_api, "DEFAULT_LYNGDORF_PORT", port)

    receiver = LyngdorfReceiver("127.0.0.1", LyngdorfModel.TDAI_1120)
    seen: list[bool] = []
    receiver.on_change(lambda: seen.append(receiver.connected))
    try:
        await receiver.connect()
        await _wait_for(lambda: transports and receiver.connected)

        # The device goes away: nothing is listening, then the link drops.
        server.close()
        transports[0].close()
        await _wait_for(lambda: seen and seen[-1] is False)
        assert not receiver.connected

        # It comes back without sending anything unprompted.
        server = await loop.create_server(_FakeAmp, "127.0.0.1", port)
        await _wait_for(lambda: seen[-1] is True, timeout=10.0)
        assert receiver.connected
    finally:
        await receiver.disconnect()
        server.close()


@pytest.mark.asyncio
async def test_link_dropped_during_reconnect_setup_is_retried(monkeypatch):
    connections = []

    class _FlappingAmp(asyncio.Protocol):
        def connection_made(self, transport):
            connections.append(transport)
            if len(connections) == 2:
                transport.close()

    loop = asyncio.get_running_loop()
    server = await loop.create_server(_FlappingAmp, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    monkeypatch.setattr(lyngdorf_api, "DEFAULT_LYNGDORF_PORT", port)

    receiver = LyngdorfReceiver("127.0.0.1", LyngdorfModel.TDAI_1120)
    seen: list[bool] = []
    receiver.on_change(lambda: seen.append(receiver.connected))
    try:
        await receiver.connect()
        connections[0].close()

        await _wait_for(lambda: len(connections) == 3, timeout=10.0)
        await _wait_for(lambda: seen[-1] is True, timeout=10.0)
        assert receiver.connected
    finally:
        await receiver.disconnect()
        server.close()
