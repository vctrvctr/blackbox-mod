"""SMPLER's MIDI notes and HARM mode (the harmonizer) under Unicorn (setup as test_samplr_live.py): a sine at the input comes out at the key's pitch, steady and without steps; MIDI
notes find the track by channel, play every mode, and let go.
Stubbed as test_samplr.py. NOT checked: how it sounds, CPU on the chip, a real MIDI cable."""
import math
# (tools/combo.py finds the image through open("test_looper_v4.py"), which test_samplr_live.py runs)

exec(open("test_samplr_live.py").read().split("# ---- the ring: what came in")[0])
MO = struct_offsets(["mch", "h_dry", "h_win", "h_sel", "mx", "drag", "v"])
VO = voice_offsets(["g_on", "g_st", "held", "on", "mnote", "env", "g_env", "g_harm", "slice", "ipos"])
VSZ = int(subprocess.run(["arm-none-eabi-gcc", "-I.", "-mthumb", "-S", "-x", "c", "-", "-o", "-"], input='#include "src/samplr.h"\nchar o_x[sizeof(struct smvoice)];', capture_output=True, text=True).stdout.split(".space")[1].split()[0])


def vc(f, name, fmt="B"):
    return struct.unpack("<" + fmt, e.uc.mem_read(SMP + MO["v"] + VSZ * f + VO[name], struct.calcsize(fmt)))[0]


F0 = 185.0                                                     # (no whole number of periods in a window: the read points must find their place)
sine = lambda a: 0.5 * math.sin(2 * math.pi * F0 * a / 48000)


def midi(*m):
    e.call("samplr_midi", *m, count=5_000_000)


def play(nb, f=sine):
    return [x for o in feed(nb, f) for x in o]


def level(x, f):
    """amplitude of frequency f in x (Hann window)"""
    n = len(x)
    c = s_ = 0.0
    for i, y in enumerate(x):
        w = 1 - math.cos(2 * math.pi * i / n)
        c += y * w * math.cos(2 * math.pi * f * i / 48000)
        s_ += y * w * math.sin(2 * math.pi * f * i / 48000)
    return 2 * math.hypot(c, s_) / n


def sounding():
    return [f for f in range(28) if vc(f, "g_on") or vc(f, "on") or vc(f, "env", "f") > 0 or vc(f, "g_env", "f") > 0]


# ---- HARM: picks LIVE by itself
npad_id = sm(OFF["id"], "i")
e.call("samplr_set_mode", 0)
if npad_id == LIVE_ID:
    e.call("samplr_select", 1, count=50_000_000)
pad = sm(OFF["id"], "i")
e.call("samplr_set_mode", 5, count=50_000_000)
check("HARM picks the live input itself", pad == 5 and sm(OFF["id"], "i") == LIVE_ID and sm(OFF["mode"], "B") == 5, (pad, sm(OFF["id"], "i")))
play(60)
check("silent with no key down (DRY off)", max(map(abs, play(4))) == 0.0)

key = lambda st: int((st + 12.5) * 1024 / 25)
for st in (12, 7, -5, -12, 4):
    touch(0, 0, key(st), 0)
    play(8)
    x = play(48)
    want = F0 * 2 ** (st / 12)
    lv = level(x, want)
    others = max(level(x, F0 * 2 ** (q / 12)) for q in (-12, -5, 0, 4, 7, 12) if q != st)
    jump = max(abs(x[i + 1] - x[i]) for i in range(len(x) - 1))
    lim = 2 * math.pi * want / 48000 * .35 * 1.6
    check(f"key {st:+d}: the input's {F0} Hz comes out at {want:.1f} Hz, well over the input's own pitch, without a step", lv > .3 and others < lv * .5 and jump < lim, (round(lv, 3), round(others, 3), round(jump, 4), round(lim, 4)))
    touch(2, 0, 0, 0)
    play(8)
check("the key up: silent", max(map(abs, play(2))) == 0.0)
touch(0, 0, key(0), 0)
play(8)
x = play(16)
check("the middle key: the input as it is, at its pitch, no beating", abs(level(x, F0) - .35) < .02 and abs(max(x) - .35) < .02, (level(x, F0), max(x)))
touch(1, 0, key(7), 0)
play(20)
x = play(48)
check("a finger that slides to another key changes the pitch", level(x, F0 * 2 ** (7 / 12)) > .3 and vc(0, "g_st", "b") == 7, level(x, F0 * 2 ** (7 / 12)))
touch(2, 0, 0, 0)
play(8)

# ---- LATCH: single taps build a chord, a second tap takes a key away
e.call("samplr_cycle", 2)
for st in (0, 4, 7):
    touch(0, 0, key(st), 0)
    play(2)
    touch(2, 0, 0, 0)
    play(2)
held = lambda: sorted(vc(f, "g_st", "b") for f in range(4) if vc(f, "g_on"))
check("LATCH: three taps of one finger hold a chord", held() == [0, 4, 7], held())
touch(0, 0, key(4), 0)
touch(2, 0, 0, 0)
play(4)
check("a second tap on a key takes it away", held() == [0, 7], held())
e.call("samplr_cycle", 2)
play(8)
check("LATCH off: all of it goes", held() == [] and max(map(abs, play(2))) == 0.0, held())

# ---- DRY
e.call("samplr_cycle", 9)
e.call("samplr_cycle", 9)
x = play(8)
check("DRY 50: the input itself at half its level", abs(max(x) - .25) < .01, max(x))
e.call("samplr_cycle", 9)
e.call("samplr_cycle", 9)

# ---- MIDI: the channel
C3 = 48
midi(0x93, C3 + 12, 127)
check("MIDI OFF: a note does nothing", sounding() == [])
e.call("samplr_cycle", 15)
check("the button waits for a note", sm(MO["mch"], "B") == 18)
midi(0x93, C3 + 12, 127)
check("the note's channel is taken (4), and it plays", sm(MO["mch"], "B") == 4 and len([f for f in range(28) if vc(f, "g_on")]) == 1, sm(MO["mch"], "B"))
play(8)
x = play(48)
check("the note an octave over C3 sounds an octave up", level(x, 2 * F0) > .3, level(x, 2 * F0))
midi(0x92, C3 + 7, 127)
check("another channel's note is not taken", len([f for f in range(28) if vc(f, "g_on")]) == 1)
for q in (4, 7, 0):
    midi(0x93, C3 + q, 100)
notes = lambda: sorted(vc(f, "mnote") - 1 for f in range(28) if vc(f, "mnote"))
check("four notes at once", notes() == [C3, C3 + 4, C3 + 7, C3 + 12], notes())
midi(0x93, C3 + 9, 100)
check("a fifth takes the voice of the one held longest", notes() == [C3, C3 + 4, C3 + 7, C3 + 9], notes())
midi(0x83, C3 + 4, 0)
midi(0x93, C3 + 7, 0)
check("note off, and note on with velocity 0, let go", notes() == [C3, C3 + 9], notes())
midi(0xB3, 123, 0)
play(8)
check("all notes off: silent", notes() == [] and sounding() == [] and max(map(abs, play(2))) == 0.0, (notes(), sounding()))

# ---- back to a sample: every mode plays notes
e.call("samplr_set_mode", 0, count=50_000_000)
check("leaving HARM brings the pad's sample back", sm(OFF["id"], "i") == 5, sm(OFF["id"], "i"))
midi(0x93, 36 + 3, 127)
o = play(2)
on = [f for f in range(28) if vc(f, "on")]
check("SLICE: D#2 plays the fourth slice", len(on) == 1 and vc(on[0], "slice") == 3 and max(o) > .1, (on, max(o)))
midi(0x83, 36 + 3, 0)
play(4)
check("and stops with the key (GATE)", sounding() == [], sounding())
midi(0x93, 20, 127)
check("a note outside the slices plays nothing", play(1) and sounding() == [])
NAMES = {1: "TAPE", 2: "ARP", 3: "GRAIN", 4: "LOOP"}
for m in (1, 4):
    e.call("samplr_set_mode", m, count=50_000_000)
    midi(0x93, C3 + 12, 127)
    play(1)
    on = [f for f in range(28) if vc(f, "on")]
    a = vc(on[0], "ipos", "i") if on else 0
    play(4)
    b = vc(on[0], "ipos", "i") if on else 0
    check(f"{NAMES[m]}: a note an octave up runs at twice the speed", len(on) == 1 and abs((b - a) - 4 * N * 2) < 8, (on, b - a, 8 * N))
    midi(0x83, C3 + 12, 0)
    play(4)
    check(f"{NAMES[m]}: and stops with the key", sounding() == [], sounding())
for m in (2, 3):
    e.call("samplr_set_mode", m, count=50_000_000)
    midi(0x93, C3 + 5, 127)
    x = [abs(y) for y in play(150)]
    check(f"{NAMES[m]}: a held note sounds", max(x) > .02, max(x))
    midi(0x83, C3 + 5, 0)
    play(120)
    check(f"{NAMES[m]}: and stops with the key", max(map(abs, play(4))) == 0.0, sounding())
e.call("samplr_set_mode", 4, count=50_000_000)
midi(0x93, C3, 127)
play(2)
e.call("samplr_set_mode", 0, count=50_000_000)
play(6)
check("changing the mode lets go of held notes", notes() == [] and sounding() == [], (notes(), sounding()))

# ---- the message poll hands notes on (no ELIRA-8 memory here)
e.call("samplr_cycle", 15)                                     # 4 -> ALL
check("then any channel", sm(MO["mch"], "B") == 17)


def poll():
    e.uc.mem_write(e.arg(1), bytes([0x9A, 36, 90]))
    e.uc.mem_write(e.arg(2), b"\0")
    e.ret(1)


e.stub(0x0804495E, poll)
e.call("lira_midi_get", 0x24002E88, 0x24038200, 0x24038210)
check("the firmware's message poll hands the note to SMPLER, and to the firmware", notes() == [36] and list(e.uc.mem_read(0x24038200, 3)) == [0x9A, 36, 90], notes())
e.call("samplr_cycle", 15)
play(6)
check("MIDI OFF lets go", notes() == [] and sounding() == [] and sm(MO["mch"], "B") == 0, notes())
print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
