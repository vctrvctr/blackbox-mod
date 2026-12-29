"""SMPLER's MIDI notes with LATCH and in a take (REC), and DRY with FREEZE, under Unicorn (setup as test_samplr_midi.py).
NOT checked: how it sounds, a real MIDI cable, two tasks at once."""
# (tools/combo.py finds the image through open("test_looper_v4.py"), which test_samplr_live.py runs)
exec(open("test_samplr_midi.py").read().split("# ---- HARM on LIVE")[0])
GO = struct_offsets(["g_bars", "g_run", "g_armed", "g_layers", "g_rec", "g_pos", "g_len", "latchm", "g_drift", "g_dry", "dry_env", "gest"])
V2 = voice_offsets(["mlat", "mrec"])
VO.update(V2)
C3 = 48
setmode = lambda m: e.call("samplr_set_mode", m, count=50_000_000)
latch = lambda: e.call("samplr_cycle", 2)
notes = lambda: sorted(vc(f, "mnote") - 1 for f in range(8, 12) if vc(f, "mnote"))
peak = lambda x: max(map(abs, x))
quiet = lambda nb: play(nb, lambda a: 0.0)
P = 185.0
hz = lambda st: P * 2 ** (st / 12)


def on(n, vel=127):
    midi(0x90, n, vel)


def off(n):
    midi(0x80, n, 0)


def tap(n, vel=127):
    on(n, vel)
    quiet(2)
    off(n)
    quiet(2)


if sm(OFF["id"], "i") == LIVE_ID:
    e.call("samplr_select", 1, count=50_000_000)
for b_ in range(2):
    e.uc.mem_write(BUFL + b_ * 0x8000, struct.pack("<8192f", *[.4 * math.sin(2 * math.pi * P * (b_ * 8192 + i) / 48000) for i in range(8192)]))
e.uc.mem_write(SMP + MO["mch"], b"\x11")                        # any channel

# ---- LATCH
for m, name in ((5, "HARM"), (1, "TAPE"), (2, "ARP"), (3, "GRAIN"), (4, "LOOP")):
    setmode(m)
    latch()
    for st in (0, 4, 7):
        tap(C3 + st)
    x = quiet(150)
    check(f"{name}, LATCH: three notes played one after another all go on", notes() == [48, 52, 55] and peak(x) > .05, (notes(), peak(x)))
    tap(C3 + 4)
    check(f"{name}: the same note again takes it away", notes() == [48, 55], notes())
    for st in (2, 5, 9):
        tap(C3 + st)
    check(f"{name}: a fifth note takes the oldest's place", notes() == [50, 53, 55, 57], notes())
    on(C3 + 12)
    latch()
    check(f"{name}: LATCH off lets go of the latched ones, not of the key that is down", notes() == [60], notes())
    off(C3 + 12)
    quiet(130)
    check(f"{name}: then silence", notes() == [] and peak(quiet(4)) == 0.0, (notes(), sounding()))
setmode(5)
latch()
tap(C3)
midi(0xB0, 123, 0)
quiet(8)
check("ALL NOTES OFF stops latched notes", notes() == [] and sounding() == [])
tap(C3)
setmode(1)
quiet(8)
check("another mode: the latched note goes, its LATCH too", notes() == [] and sounding() == [] and sm(GO["latchm"], "B") == 0, (notes(), sounding(), sm(GO["latchm"], "B")))
setmode(5)
latch()
tap(C3)
e.call("samplr_stop_all", count=50_000_000)
quiet(8)
check("PANIC stops latched notes", notes() == [] and sounding() == [])
setmode(0)
latch()
tap(36 + 2)
quiet(40)
check("SLICE: LATCH does not count for notes (it belongs to SEQ)", notes() == [], notes())
latch()

# ---- REC
g = lambda n, f="B": sm(GO[n], f)


def take(at_start=()):
    """REC, up to the start of the take"""
    e.uc.mem_write(SMP + GO["g_bars"], b"\1")
    e.call("samplr_gest", 0)
    for _ in range(400):
        quiet(1)
        if g("g_run") and g("g_rec", "b") >= 0:
            return
    raise SystemExit("the take did not start")


def to(pos):
    while g("g_pos", "i") < pos:
        quiet(1)


def wait_end():
    p = g("g_pos", "i")
    while True:
        quiet(1)
        q = g("g_pos", "i")
        if q < p:
            return
        p = q


def nev(L=0):
    return struct.unpack("<H", e.uc.mem_read(struct.unpack("<I", e.uc.mem_read(SMP + GO["gest"], 4))[0] + 2 * L, 2))[0]


def loop_levels(sts):
    """one pass: for each tenth of the loop, which of the pitches sound"""
    x = quiet(375)
    n = len(x) // 10
    return ["".join(str(st) + " " for st in sts if level(x[k * n + 1500:(k + 1) * n], hz(st)) > .03).strip() for k in range(10)]


setmode(5)
take()
to(20000)
on(C3 + 7, 127)
to(39000)
off(C3 + 7)
to(48500)
on(C3 - 5, 64)
to(67000)
off(C3 - 5)
wait_end()
check("HARM: the notes are in the take (two presses, two ends)", g("g_layers") == 1 and nev() == 4, (g("g_layers"), nev()))
got = loop_levels((7, -5))
check("... and play by themselves, at their pitch and in their place", got[3] == "7" and got[6] == "-5" and got[0] == got[1] == got[9] == got[4] == "", got)
check("... again on the next pass", loop_levels((7, -5)) == got)
x = quiet(375)
n = len(x) // 10
r = level(x[6 * n + 1000:7 * n], hz(-5)) / level(x[3 * n + 1000:4 * n], hz(7))
check("... each with its velocity", .4 < r < .62, r)
# overdub with a finger and a note at the same time, on top
e.call("samplr_gest", 0)
while g("g_rec", "b") != 1:
    quiet(1)
to(76000)
touch(0, 0, 512, 0)                                                # (one octave shown: the middle is a key between 0 and +12)
KST = vc(0, "g_st", "b")
on(C3 + 12)
quiet(20)
off(C3 + 12)
quiet(20)
touch(2, 0, 0, 0)
wait_end()
check("a second layer with a finger and a note together", g("g_layers") == 2 and nev(1) == 4, (g("g_layers"), nev(1)))
x = quiet(375)
seg = x[78000:82000]
check("... both come back", level(seg, hz(12)) > .1 and level(seg, hz(KST)) > .1 and level(x[86500:88500], hz(12)) < .03, (KST, level(seg, hz(12)), level(seg, hz(KST)), level(x[86500:88500], hz(12))))
e.call("samplr_gest", 3)
quiet(8)
check("CLR: silence", peak(quiet(4)) == 0.0 and sounding() == [])
# a latched note over the end of the take: it is not played twice
latch()
take()
to(30000)
tap(C3 + 4)
wait_end()
check("LATCH in a take: at its end the take plays the note, the live one is gone", notes() == [] and g("g_layers") == 1, notes())
got = loop_levels((4,))
check("... from where it was played to the end", got[1] == "" and got[5] == got[8] == "4", got)
e.call("samplr_gest", 3)
quiet(8)
tap(C3 + 7)                                                        # latched before the take: part of it from its start
take()
to(50000)
tap(C3 + 7)                                                        # ... and taken away in the middle
wait_end()
got = loop_levels((7,))
check("a note latched before REC is in the take from its start, until it was taken away", got[0] == got[3] == "7" and got[7] == "", got)
e.call("samplr_gest", 3)
latch()
quiet(8)
# the other modes
for m, name, note in ((0, "SLICE", 36 + 5), (1, "TAPE", C3), (2, "ARP", C3), (3, "GRAIN", C3), (4, "LOOP", C3 + 12)):
    setmode(m)
    e.uc.mem_write(SMP + MO["mx"], struct.pack("<hh", 300, 500))
    take()
    to(30000)
    on(note)
    to(45000)
    off(note)
    wait_end()
    e.uc.mem_write(SMP + MO["mx"], struct.pack("<hh", 900, 100))   # (the place is the one it was played from, not the last touch)
    w = [peak(quiet(1)) for _ in range(375)]
    idx = [i for i, y in enumerate(w) if y > .01]
    check(f"{name}: a note in a take comes back in its place", nev() == 2 and idx and 112 <= idx[0] <= 170 and idx[-1] < 260, (nev(), idx[:1], idx[-1:]))
    e.call("samplr_gest", 3)
    quiet(100)
    check(f"{name}: CLR: silence", peak(quiet(4)) == 0.0, sounding())
setmode(5)
take()
to(20000)
on(C3)
e.call("samplr_gest", 3)
off(C3)
quiet(8)
check("CLR while a note is down: nothing stays", notes() == [] and sounding() == [] and nev() == 0, (notes(), sounding(), nev()))

# ---- DRY with FREEZE
e.call("samplr_select", 1, count=50_000_000)
check("(LIVE)", sm(OFF["id"], "i") == LIVE_ID)
play(300)
for _ in range(2):
    e.call("samplr_cycle", 9)
a = peak(play(6))
e.call("samplr_live_freeze")
b = peak(play(6))
check("HARM, LIVE frozen: DRY goes on giving the input", abs(a - .25) < .01 and abs(b - a) < .01, (a, b))
check("... silent when the input is", peak(quiet(3)[-256:]) == 0.0)
e.uc.mem_write(SMP + OFF["lp_a"], struct.pack("<i", LEN_L - 30000))
G2 = 311.0
on(C3 + 12)
x = play(60, lambda k: .5 * math.sin(2 * math.pi * G2 * k / 48000))[4000:12000]
check("... a key plays what was kept while DRY is the new input", level(x, 2 * F0) > .2 and abs(level(x, G2) - .25) < .02 and level(x, F0) < .05, (level(x, 2 * F0), level(x, G2), level(x, F0)))
off(C3 + 12)
quiet(8)
for _ in range(2):
    e.call("samplr_cycle", 9)
setmode(3)
quiet(120)
e.uc.mem_write(SMP + GO["g_drift"], struct.pack("<b", 4))
e.uc.mem_write(SMP + MO["mx"], struct.pack("<hh", 900, 500))
on(C3)
wet = level(quiet(80)[8000:], F0)
off(C3)
quiet(150)
for _ in range(3):
    e.call("samplr_cycle", 9)
on(C3)
x = quiet(80)[8000:]
env = struct.unpack("<f", e.uc.mem_read(SMP + GO["dry_env"], 4))[0]
off(C3)
check("GRAIN, LIVE frozen: DRY plays what was kept under the grains", env > .99 and level(x, F0) > .25, (env, wet, level(x, F0)))
quiet(150)
check("... and stops with them", peak(quiet(4)) == 0.0)
on(C3)
quiet(20)
e.call("samplr_live_freeze")
quiet(40)
env = struct.unpack("<f", e.uc.mem_read(SMP + GO["dry_env"], 4))[0]
off(C3)
quiet(150)
check("... and when LIVE goes on", env == 0.0 and peak(quiet(4)) == 0.0, env)
print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
