# Oracle testing

`tests/test_oracle_hvsc.py` validates the Music Assembler player byte-for-byte
against the [`sidtrace`](https://github.com/anarkiwi/sidtrace) oracle — a patched
`sidplayfp` run in Docker — reusing the shared
`pysidtracker.make_oracle_fixtures`.

## How it works

1. **Resolve** each tune from a local `$HVSC` tree, else a cache dir, else an
   HVSC mirror download. HVSC `.sid` files are copyright works and are never
   committed.
2. **Render the oracle** with the `anarkiwi/sidtrace` image, which streams a
   zstd CSV of every changed SID write annotated with cycle/interrupt timing.
   The CSV is cached per tune (`.tunecache/csv`).
3. **Frame** the CSV into a per-frame 25-register grid; the cadence is the
   median interrupt-raise interval taken from the CSV itself.
4. **Compare** `oracle_hvsc.render(data, 1, ...)` (the survey renderer) against
   the oracle grid, aligning over the player's one leading silent play call (`max_lead`).

The tests are marked `oracle` and excluded from the default suite (they need
Docker + network); a dedicated CI job runs `pytest -m oracle -n auto --dist=worksteal`. They are
**never skipped** — a broken HVSC download or Docker oracle fails the test
instead of masking a regression.

## Coverage

One representative HVSC tune per supported player variation (standard `$1021`
PSID, image-loads-at-base, relocated player, native self-start song), all
byte-exact over their whole song length, plus one tune per player feature over
its whole song (`tests/test_oracle_songs.py`). See the table in [format.md](format.md#byte-exact-verdict).

## Synthetic songs

[`tests/synthetic.py`](../tests/synthetic.py) builds a song over the standard
`$1021` player of 3LUX Intro whose patterns, orderlists, instruments and
arpeggio programs are all its own, chosen to reach the play-routine paths the
HVSC tunes leave untaken (vibrato, both filter forms, tied notes, every pulse
mode, arpeggios through a carry and a borrow, filter rows in instrument
programs, the silence terminator). `tests/test_synthetic.py` plays it for
1200 calls on the spec and on the tune's own 6502 and compares the SID
registers and RAM every call, then runs the 6502 under
[`deity_informant_evidence.coverage`](https://github.com/anarkiwi/deity-informant-evidence)
and requires every instruction reachable from init and play, and both
directions of every branch, to have run. The six that cannot (a branch whose
direction the preceding instruction fixes, and the fill after it) are listed
with their reason in the test, so a new gap or a newly reachable path fails it.
Later builds (orderlist tempo/jump, program jump) have other code and are
covered by their tunes.

## HVSC oracle survey

[`scripts/oracle_hvsc.py`](../scripts/oracle_hvsc.py) plugs `Player` into the
[`pysidtracker.survey`](https://github.com/anarkiwi/pysidtracker/blob/main/docs/survey.md)
whole-song comparison against the `sidtrace` oracle (Docker), over every subtune
of every HVSC tune SIDId names `Music_Assembler` or `(Music_Assembler/MC)`
(`PLAYER`). The `-m oracle` test renders through the same function. Its `info`
reports the decoded build: `load_offset` (image load address minus the nominal
player base, the play entry less `$21`: `0`, or `33` for a rip starting at the
play routine), `relocated` (base other than `$1000`), `tempo` (the play-call
divider reload after init), `Layout.as_info()`'s facets, each with a `<facet>.src`
provenance (`order_step`, `order_tempo`, `order_jump`, `program_jump`,
`transrep_byte`, `vib_out`, `init`), and `pysidtracker.cadence_info`'s
`rsid`, play `trigger`, `speed` (calls per PAL frame) and `dynamic`. A tune the
reader cannot decode raises `MusicAssemblerParseError` (a
`pysidtracker.SidParseError`), which the survey records as `not_decompiled`.

```bash
pip install "pysidtracker[survey]>=0.38.0"
python -m pysidtracker.survey find $HVSC --player '^\(?music_assembler(/mc)?\)?$' --out .hvsc-survey/tunes.csv
PYTHONPATH=scripts python -m pysidtracker.survey run $HVSC .hvsc-survey/tunes.csv \
    --work .hvsc-survey --render oracle_hvsc:render --jobs 16
python -m pysidtracker.survey report .hvsc-survey/results.csv
python -m pysidtracker.survey triage .hvsc-survey
PYTHONPATH=scripts python -m pysidtracker.survey diff $HVSC .hvsc-survey/tunes.csv <md5>_<song> \
    --work .hvsc-survey --render oracle_hvsc:render
```

`.hvsc-survey/` holds copyright-derived traces and is gitignored.

Helpers for working through a survey:

- `scripts/survey_sample.py SRC DST --per-class N` copies a stratified sample
  (whole tunes per failure class, with their cached oracle traces) into `DST`
  for a quick `survey run`, with each class's keys in `DST/classes/<class>.txt`;
  `python -m pysidtracker.survey compare RESULTS DST/classes/*.txt` tallies a
  later run's verdicts per class.
- `scripts/layout_census.py HVSC tunes.csv` tallies which player builds
  `pymusicassembler.layout` finds, statically and after init.
- `scripts/layout_mismatch.py TUNE.sid [SONG ...]` names the routine where a
  `not_decompiled` subtune's player (after init) leaves the layout's routine
  chain, and each literal byte there that differs (`+offset:expected>actual`).
- the shared `pysidtracker disasm TUNE.sid [START [END]]` command
  (`pysidtracker.disasm`, pysidtracker >= 0.15) disassembles a tune image, the
  tune's init/play entries labelled and `--after-init` the image state after
  init.

## Pathdiff xfails

`tests/test_pathdiff.py` (marked `oracle`) runs `tests/fixtures/pathdiff.json`: one
strict xfail per top fix of [`pysidtracker.pathdiff`](https://github.com/anarkiwi/pysidtracker/blob/main/docs/pathdiff.md),
the corpus-wide localisation of the survey's divergences to the fewest fixes.
Each case is the fix's representative subtune, failing with whydiff's
explanation until the fix lands. Cases name this player as
`format:musicassembler` (the `pysidtracker.formats` entry point). After a survey
`run`, regenerate (existing ids are kept) and drop fixed cases with `--prune`:

```bash
python -m pysidtracker.pathdiff build $HVSC .hvsc-survey/tunes.csv --work .hvsc-survey \
    --left 6502 --right format:musicassembler --jobs 28 --force
python -m pysidtracker.pathdiff rank --work .hvsc-survey \
    --right format:musicassembler --explain 10
python -m pysidtracker.pathdiff xfails --work .hvsc-survey \
    --right format:musicassembler --manifest tests/fixtures/pathdiff.json --top 15 --verify
```

`rank` writes `fixes.csv` and `explain/<rank>.txt` (whydiff) under
`.hvsc-survey/pathdiff/6502-format.musicassembler/`. To pre-fetch the cases' tunes:
`pysid-tune-fetch --tests tests/fixtures/pathdiff.json`.

## Running locally

```bash
pip install -e ".[dev]"
export HVSC=/path/to/HVSC/C64Music          # optional; else fetched from a mirror
docker pull anarkiwi/sidtrace:latest
pytest -m oracle -n auto --dist=worksteal
```

## Playspec proofs

`tests/test_playspec.py` checks the spec against the tune's own 6502 run (the full
64 KiB outside the stack page and the SID/IO window equal after every call), the
streams it opens against the song grammar, and, marked `oracle`, a translation-
validation proof that `voice[0].parse` equals the row reader of Space Invadarz on
Vacation for all initial memory, and bounded checking of the tempo invariant. The
proof takes about 13 minutes and runs in the oracle CI job.
