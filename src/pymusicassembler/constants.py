"""Constants for the Music Assembler player and song format.

Work-cell and table addresses are per build; :mod:`pymusicassembler.layout`
reads them from the player code.
"""

# SID register layout facts live in pysidtracker.registers, the chip's register
# count in vagrant_moses.sidorder, and the video timing in vagrant_moses.memmap.
from pysidtracker import registers as _reg

VOICES = _reg.SID_VOICES
CTRL_REG = _reg.CTRL

# Pattern byte grammar boundaries.
NOTE_MAX = 0x5F  # < 0x60: a note (+ trailing control byte)
DUR_MIN = 0x60  # 0x60..0x7F: bare duration token
INSTR_MIN = 0x80  # 0x80..0x9F: instrument select (id = value & 0x1F)
INSTR_MAX = 0x9F
LONGDUR_MIN = 0xA0  # 0xA0..0xFE: long-duration token (dur = value & 0x1F)
PATTERN_END = 0xFF
ORDER_END = 0xFF  # orderlist terminator -> loop to start
SILENCE_PATTERN = 0xFE  # orderlist pattern id $FE: gate off, no row
ORDER_TEMPO = 0xFC  # orderlist command (later builds): set the tempo reload
ORDER_JUMP = 0xFD  # orderlist command (later builds): jump to entry n

# Note-control byte ($1141) bit meanings (the byte after a note).
CTL_FILTER = 0x80  # inline filter command attached
CTL_VIBARP = 0x20  # inline vibrato/arp params attached
CTL_TRIGGERED = 0x40  # note-trigger latch (set after the trigger frame)
CTL_DUR_MASK = 0x1F

# Instrument record byte offsets (8-byte record).
INSTR_RECORD_SIZE = 8
INSTR_COUNT = 32  # the editor's preset table: ids $80-$9F
INSTR_AD = 0
INSTR_SR = 1
INSTR_WAVEFORM = 2
INSTR_PULSE_INIT = 3
INSTR_PULSE_STEP = 4
INSTR_ARP_SPEED = 5
INSTR_ARP_STEP = 6
INSTR_PORTA = 7

# Inner (arpeggio) programs, indexed by the instrument flags byte's low nibble.
ARP_COUNT = 16
ARP_ROW_LEN = 3  # one program row: (wave, note, filter)

# P. preset bank ("P-SAVE PRESET"): a bare .prg loading at $4300 with 16 arpeggio slots of 32 bytes, then 32 preset records (the song's Instrument layout).
PRESET_BANK_LOAD = 0x4300
PRESET_BANK_ARP_SLOT = 32
PRESET_BANK_PRESETS = 32
PRESET_BANK_BODY = (
    ARP_COUNT * PRESET_BANK_ARP_SLOT + PRESET_BANK_PRESETS * INSTR_RECORD_SIZE
)

# Program terminator markers (the row-start byte where a new row would begin).
PROGRAM_JUMP = 0xFD  # jump: the following byte is the row to continue at
PROGRAM_STOP = 0xFE  # stop: the program ends after the last row
PROGRAM_RESTART = 0xFF  # restart: the program loops to its first row

# Fixed table sizes the reader extracts.
FREQ_TABLE_LEN = 96  # note frequency table entries

# Standard Music Assembler entry points (PSID header normally matches).
DEFAULT_LOAD = 0x1021
DEFAULT_INIT = 0x1048
DEFAULT_PLAY = 0x1021

# Native Music Assembler editor song ("S." file, Triad v1.4) layout.  The
# native song is the player+data image with a self-starting IRQ-install
# stub at its base in place of a PSID header.  Relative to the player base
# the play routine is at +$21, init at +$48, the IRQ handler at +$18, and
# the tempo-prescaler cell (which anchors the base) at +$90.
NATIVE_PLAY_OFFSET = 0x21
NATIVE_INIT_OFFSET = 0x48
NATIVE_IRQ_OFFSET = 0x18
NATIVE_TEMPO_OFFSET = 0x90
NATIVE_STUB_LEN = 0x21  # bytes the self-start stub occupies (base..base+$20)
NATIVE_BASE_MIN = 0x0400  # the editor relocates a song anywhere in $0400-$FF00
NATIVE_BASE_MAX = 0xFF00
NATIVE_IRQ_EXIT = 0xEA31  # KERNAL IRQ return the stub's handler jumps to
