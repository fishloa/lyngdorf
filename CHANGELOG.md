# Changelog

## 3.1.0

**Breaking** for code still on the 2.3 suffixed names. Code already on the 3.0
names needs no change. See [MIGRATION.md](MIGRATION.md).

### Removed

- Receiver `source_selector`, `sound_mode_selector`,
  `room_perfect_position_selector`, `voicing_selector`,
  `audio_information_reading`, `video_information_reading`,
  `audio_input_reading`, `video_input_reading` and `streaming_source_reading`,
  deprecated since 3.0. Drop the suffix.
- ZoneB `source_selector`, `audio_input_reading` and
  `streaming_source_reading`, likewise.

## 3.0.1

### Fixed

- TDAI-1120 and TDAI-3400: a source, RoomPerfect position or voicing changed
  after connecting is now followed. The amp pushes the bare index, which was
  ignored until the next reconnect. Thanks to @Pharkie (#65).
- `connected` goes `False` when the device drops off the network, and
  `on_change` callbacks run when the link drops and returns. A link that dies
  without closing is still only noticed by the keepalive, after about six
  minutes. Thanks to @Pharkie (#65).
- A link that dropped again while reconnecting was never retried.

## 3.0.0

**Breaking.** The structural-capability objects move to the natural names, and
the flat 2.x properties are gone. Code already on the 2.3 suffixed names keeps
working unchanged. See [MIGRATION.md](MIGRATION.md).

### Changed

- Receiver `source`, `sound_mode`, `room_perfect_position` and `voicing` now
  return a `Selector`; `audio_information`, `video_information`, `audio_input`,
  `video_input` and `streaming_source` now return a `Reading`. All but `source`
  are `None` on a model whose protocol does not define them.
- ZoneB `source` now returns a `Selector`; `audio_input` and
  `streaming_source` now return a `Reading | None`.

### Deprecated (removed in 3.1)

- The suffixed 2.3 names (`source_selector`, `audio_input_reading`, ...), now
  aliases that return the same object as the natural name.

### Removed

- Receiver `power_on`, `set_power`, `muted`, `set_muted`, `sources`,
  `set_source`, `sound_modes`, `set_sound_mode`, `room_perfect_positions`,
  `set_room_perfect_position`, `voicings`, `set_voicing`, `audio_inputs`,
  `video_inputs`, `stream_types` and `max_volume`.
- ZoneB `power_on`, `set_power`, `muted`, `set_muted`, `sources` and
  `set_source`.

## 2.3.0

A bridge release: the structural-capability objects arrive under temporary
names next to the old flat properties, which keep working and now emit
`DeprecationWarning`. lyngdorf 3.0 removes the flat names and moves the
objects to the natural names; see [MIGRATION.md](MIGRATION.md).

### Added

- `Reading`, `Selector` and `Switch` (exported from `lyngdorf`). A feature a
  model's protocol does not define has no object at all, so `is None` is the
  capability check.
- Receiver: `power`, `mute` and `source_selector` (always present; on the
  TDAI-2170 the selector covers its fixed hardware source table),
  `sound_mode_selector`, `room_perfect_position_selector`, `voicing_selector`
  (`Selector | None`), `audio_information_reading`, `video_information_reading`,
  `audio_input_reading`, `video_input_reading`, `streaming_source_reading`
  (`Reading | None`).
- ZoneB: `power`, `mute`, `source_selector` (always present),
  `audio_input_reading`, `streaming_source_reading` (`Reading | None`).

### Deprecated (removed in 3.0)

- Receiver `power_on`, `set_power`, `muted`, `set_muted`, `source`, `sources`,
  `set_source`, `sound_mode(s)`, `set_sound_mode`, `room_perfect_position(s)`,
  `set_room_perfect_position`, `voicing(s)`, `set_voicing`, `audio_input(s)`,
  `video_input(s)`, `audio_information`, `video_information`,
  `streaming_source`, `stream_types`.
- ZoneB `power_on`, `set_power`, `muted`, `set_muted`, `source`, `sources`,
  `set_source`, `audio_input`, `streaming_source`.

## 2.2.2

### Fixed

- Connecting to a receiver logged a WARNING per message it did not define
  ("Model X does not support message Y; skipping callback registration")
  on every connect attempt, including every Home Assistant setup retry for
  an offline device (#61). `Receiver._register_callbacks` now registers only
  the messages the model defines. The WARNING is reserved for a genuine
  protocol-table gap.

## 2.2.1

### Fixed

- `Player.next_track()` sent `{"control":"next_"}`, which the MP-60 answers
  with HTTP 500 "Directory is empty" and which ends the stream. `next_` is
  only the key in the now-playing `controls` dict; the action is `next`.
  `Control.NEXT_TRACK` keeps the value `next_` for parsing, and the new
  `Control.action` property gives the name to send. Measured on an MP-60
  with Spotify Connect - see [docs/mp-60.md](docs/mp-60.md).

## 2.2.0

Mostly a hardware-truth release: a P200 owner measured a real device
against the vendor manual and the manual lost repeatedly. See
[docs/p-series.md](docs/p-series.md) for the probe results, which are
now the authoritative record for that family.

### Breaking

- **`LyngdorfReceiver.lipsync_range` is removed.** Use
  `receiver.lipsync.range`, which is structural — available at
  construction, before the device has reported anything. The alias was
  added in 2.1 as a deliberately time-boxed bridge for consumers
  crossing 1.11 → 2.1, whose version-bump PR could carry no code. That
  crossing is done, so it goes: keeping it would have made a temporary
  bridge into a permanent second way of asking one question, which is
  what it was built to avoid.
- The **whole P series now reports streaming** (`has_streaming=True`,
  `player is not None`). Previously all three models were configured as
  having no streaming module. A consumer that treats `player is None` as
  "this is a P-series processor" will change behaviour. The P200 is
  measured; the P100 and P300 rest on the vendor manual, which marks
  every other P100 restriction explicitly and leaves `11 Internal
  Player` unmarked (#60).
- **`audio_inputs` for the whole P series is rebuilt**, merging both
  published tables because neither is correct alone. The manual supplies
  the physical inputs — `2` (8 Channel Analog) and `13`–`17` (Analog
  1–5) appear in no MP table. MP supplies `20`–`24` and the per-service
  streaming inputs: a real P200 reports Audio Return Channel as `24`,
  while the manual gives `21` to ARC and MP gives `21` to "16-Channel
  2.0". On that range the manual is not merely incomplete — it names an
  index *wrong*, so an input the device really reports would render as
  something else. Index-to-name lookups on all three P models change.

### Added

- `VolumeControl.maximum_volume` — the device's live `!MAXVOL` ceiling,
  on the control rather than the receiver, with capability expressed as
  the `VolumeControl` subtype (#54). A user-set safety ceiling that
  *clamps writes*, not the hardware range; `range` is still the
  hardware's capability and its meaning is unchanged. Read-only by the
  device's own constraint — a real P200 ignores `!MAXVOL(300)`.
- A **loud, latched error** when a model configured as streaming cannot
  reach its `:8080` API, or gets a response it cannot parse. Everything
  on that path logged at `DEBUG`, so a wrong `has_streaming` was
  indistinguishable from a device with nothing to show. Reports once per
  outage at `ERROR` naming host and port; recovery logs at `WARNING` and
  re-arms.
- `!STREAMTYPE` / `!ZSTREAMTYPE` mapped and queried at setup for the P
  series.
- A **warning when a device reports an audio-input index the library has
  no name for**, latched per index. The protocol offers no way to
  enumerate audio inputs — there is `!SRCS` for sources but nothing
  equivalent here, so `ModelConfig.audio_inputs` is the *only* mapping
  that exists and is maintained by hand. An index missing from it is a
  gap in this library's data, and previously the user just saw
  `audio-13` with nothing said.

### Changed

- `lookup_model` strips surrounding whitespace (#58). The input is a
  vendor's UPnP `modelName`, which reaches the library unnormalised — a
  stray space made a fully supported device abort discovery as
  `unsupported_model`. A **brand prefix is still not matched**, and that
  is deliberate: a substring match that guesses wrong yields the wrong
  `ModelConfig`, which connects happily and then misbehaves quietly.
- **P200 Zone B volume floor is `-99.0`**, not `-99.9` — measured
  (`!ZVOL(-999)` reads back `!ZVOL(-990)`). The main zone really does
  reach `-99.9` on the same unit, so this is a genuine per-zone
  difference. Roughly 0.7% of Zone B slider travel for a consumer
  mapping through `range`.

### Fixed

- **`LyngdorfApi` leaked an aiohttp session per instance.** `_ensure_poll`
  builds a `StreamingClient` that owns its session, and
  `async_disconnect` never closed it — `LyngdorfReceiver.disconnect`
  does, so this only bit a direct `LyngdorfApi` user. Fixed with the same
  ownership rule the session itself follows: close only what this object
  created.
- **The poll task is now awaited to a stop before its session closes**
  (`NowPlayingPoll.aclose`). `stop()` only requests cancellation, so the
  dying task's last in-flight request could lazily recreate the session
  that had just been closed.

### Deprecated

- `LyngdorfReceiver.max_volume` — use `volume.maximum_volume`, and
  `isinstance(volume, VolumeControl)` for the capability check. Removed
  in 3.0.

### Documentation

- **Firmware provenance disclosed.** Some static lookup tables — stream
  type indices in particular — were recovered by disassembling ARM
  binaries from official firmware packages, because `!STREAMTYPE`
  returns bare integers no manual explains. Packages, versions, binaries
  and addresses in [docs/firmware-provenance.md](docs/firmware-provenance.md);
  per-model tables in [docs/oracle/](docs/oracle/), each tagged
  `firmware-verified`, `spec-verified` or `code-only`.
- `docs/p-series.md` gains a "Hardware measurements" section recording
  volume ranges, `!MAXVOL` semantics, standby behaviour, the queries that
  are *legal but silent* on a P200, and corrections to the manual.
- `!DEFVOL` is documented as deliberately not modelled. It is a
  speaker-safety setting that takes effect at power-on, when nobody is
  at the controls, and a bad write is silent until the device next
  wakes.

### Known gaps

- Volume writes are **silently discarded in standby** on a P200 — no
  error, no state change, indistinguishable from a write that landed
  (#59). Source selection is not affected; `!SRC(n)` powers the zone on.
  Unresolved in this release.

## 2.1.0

The release that finished the 2.0 migration: every `DeprecationWarning`
naming 2.1 is now a hard error, and the last executor hop is gone.
Reconstructed after the fact — this release shipped without a changelog
entry.

### Breaking

- **The entire compatibility shim layer is deleted** — 1169 lines.
  `_compat.py`, `lyngdorf/device.py`, the package and `const` module
  `__getattr__` blocks, one shim in `diagnostics`, and the eleven
  deprecated `has_*_feature()` predicates on `LyngdorfModel`. Every one
  of these carried a `DeprecationWarning` naming 2.1 as its removal.

  Removed with it: `lyngdorf.device` and `lyngdorf.const` as importable
  submodule paths, `Receiver` (use `LyngdorfReceiver`),
  `async_create_receiver` / `async_find_receiver_model` /
  `async_get_device_serial`, and `async_probe_device_capabilities`.

  `lyngdorf/api.py` is deliberately **not** deleted despite #52. It is
  not a shim — it is the live wire client, and `receiver.py` builds one.

### Changed

- **The SSDP M-SEARCH is real asyncio**, not `run_in_executor`. This was
  the library's last executor hop and the blocker on the consuming
  integration's platinum tier, whose async-dependency rule admits no
  exceptions. Uses `loop.create_datagram_endpoint`, deliberately *not*
  connected to the remote — a connected socket would drop a reply
  arriving from any source port other than 1900, and a device is not
  obliged to answer from the port it was asked on. Still unicast to a
  known host, so a device on another subnet can still be added by IP.
  Verified against a real MP-60.

### Deprecated

- `LyngdorfReceiver.lipsync_range` — kept for exactly one release as a
  migration bridge, removed in 2.2. On 2.1 it is redundant (`lipsync` is
  structural, so `lipsync.range` answers the same question), but no
  single spelling is valid on both 1.11 and 2.1, and the change can only
  land at the version bump — the one PR not allowed to carry code (#55).

  Do **not** reach for `LyngdorfModel.config.lipsync_default_range` as
  an alternative: `ModelConfig` is not exported, so that returns a type
  the package does not support.

### Documentation

- The UPnP description server's port is recorded as **device-assigned
  and unpredictable**, measured against a real MP-60 rather than guessed
  — a high ephemeral port serving a UUID-named XML file. `8080` was the
  standing assumption and is wrong: that is `STREAMMAGIC_PORT`, the
  streaming module's JSON API, a different daemon. Three services, three
  ports, easily conflated.

### Infrastructure

- CI runs on the `2.1` branch, not only `main`.

## 2.0.0

Breaking. See [MIGRATION.md](MIGRATION.md) for the complete 1.x → 2.0
table; every renamed or relocated member keeps working in 2.0 as a
`DeprecationWarning` shim, deleted in 2.1.

### Breaking

- Every write is `async def` and must be awaited. All 18 property setters
  are removed with no shim — assignment is now a static error, so a type
  checker finds every call site.
- `volume` and `lipsync` are now control objects, not numbers. They keep
  their names, so this compiles and misbehaves: read `.value`.
- `create_receiver` raises `UnsupportedModelError`, never
  `NotImplementedError`. Applies through the shim.
- Structural capability replaces `has_*_feature()`: check
  `player is not None`, `zone_b is not None`, `remote is not None`,
  `Trim.X in trims`.
- `*_range is None` as a capability flag is gone. Check for the control's
  existence instead.
- Submodule import paths (`lyngdorf.device`, `lyngdorf.api`) are removed.
  Import from `lyngdorf` (the package root).
- Module-level deprecation warnings fire once per import (PEP 562).
- `un_register_notification_callback` removed with no shim.

### Added

- `create_receiver(host, *, session=None)` — the factory with session
  injection and model auto-detection.
- `discover_model(host)` / `discover_ssdp_location(host)` /
  `fetch_device_serial(location, *, session=None)` — the discovery split.
- `UnsupportedModelError` — typed exception for unknown devices.
- `NowPlayingPoll` in `streaming/poll.py` — the extracted poll loop.
- `NumericControl.set()`, `SteppableControl.up()`/`.down()` — the control
  object write surface.
- `Player` / `Remote` / `ZoneB` components — per-capability objects.
- `py.typed` — inline types shipped in the wheel.

### Changed

- All :8080 streaming HTTP driven by aiohttp, not http.client.
- `LyngdorfApi` delegates streaming to `NowPlayingPoll`.
- Session ownership decided in `LyngdorfReceiver.__init__` exactly once.

### Removed

- `async_create_receiver`, `async_find_receiver_model`,
  `async_get_device_serial` — renamed with shims.
- `Receiver` — renamed to `LyngdorfReceiver` with shim.
- `async_probe_device_capabilities` — renamed to `probe_capabilities`
  with shim.
- Ten model-specific receiver subclasses (`MP60Receiver`, etc.).
- `attrs` dependency.
- All `has_*_feature()` methods — shimmed, deleted in 2.1.
- All property setters — removed with no shim, static error at call site.

### Fixed

- The now-playing poll's HTTP is genuinely cancellable (aiohttp vs
  http.client-in-executor, #45).
- Connection-per-write for transport controls with `Connection: close`
  preserves the device's limited slot count (#29, #31).
- The single retained `run_in_executor` (UDP M-SEARCH) is bounded, D8.
