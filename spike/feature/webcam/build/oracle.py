#!/usr/bin/env python3
"""The judge's oracle for the video class's host modules (steps 01, 02, 03, 04, 05, 08, 10, 11).

A second implementation in Python of what each REQUEST (set/issues/NN.md) says, and the generator of the
eight held-out tests:

    python3 oracle.py        rewrites ../set/proofs/<module>_proofNN_test.cho (formatted with the pinned
                             compiler) and runs each against the judge's cancho reference (ref/src)

Every expected number in a test is computed here. The camera's numbers are read here from
in/camera.descriptors.hex (one line of hex: an 18-byte device descriptor, then the 1,155-byte configuration).

Where a request leaves a case open, the oracle raises Unclear (so no test can assert on it by accident) or
answers a LIST of outcomes, and the test accepts any of them. judge-list.md names every such case.

Standard library only; deterministic. A test oracle only.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(HERE)
SCRATCH = os.path.dirname(RUN)
CANCHO = os.path.join(os.path.dirname(SCRATCH), "cancho-d44389e2", "bin", "cancho")
PROOFS = os.path.join(RUN, "set", "proofs")
PENDING = os.path.join(HERE, "pending")
REF = os.path.join(HERE, "ref", "src")
ENV = dict(os.environ, TMPDIR=os.path.join(SCRATCH, "tmp"))
MAXI = 9223372036854775807
MINI = -MAXI - 1
TWO31 = 2147483648


class Unclear(Exception):
    """The request does not say what is answered here: nothing may be asserted."""


# ====================================================================================
# The camera, read from the hex file
# ====================================================================================

def camera():
    text = open(os.path.join(RUN, "in", "camera.descriptors.hex")).read()
    lines = text.split("\n")
    assert len(lines) == 2 and lines[1] == "", "one line of hex and a newline"
    raw = bytes.fromhex(lines[0])
    assert len(raw) == 1173 and raw[0] == 18 and raw[1] == 1, "an 18-byte device descriptor first"
    cfg = raw[18:]
    assert len(cfg) == 1155 and cfg[0] == 9 and cfg[1] == 2 and cfg[2] + 256 * cfg[3] == 1155
    return cfg


CAM = camera()


def descriptors(b):
    """(offset, length, type) of each descriptor of well-formed bytes."""
    out = []
    at = 0
    while at < len(b):
        assert b[at] >= 2 and at + b[at] <= len(b)
        out.append((at, b[at], b[at + 1]))
        at += b[at]
    return out


def camera_streaming():
    """The camera's streaming interface: its number, the bounds of its class part, and for each alternate
    with an endpoint (setting, endpoint offset, address, attributes, packet field, interval)."""
    ds = descriptors(CAM)
    number = None
    part = None
    alts = []
    cur = None
    for i, (at, l, t) in enumerate(ds):
        if t == 4:
            cur = None
            if CAM[at + 5] == 0x0E and CAM[at + 6] == 2:
                if number is None:
                    number = CAM[at + 2]
                    end = len(CAM)
                    for at2, l2, t2 in ds[i + 1:]:
                        if t2 in (4, 5):
                            end = at2
                            break
                    part = (at + 9, end)
                elif CAM[at + 2] == number:
                    cur = CAM[at + 3]
        elif t == 5 and cur is not None and cur != 0:
            alts.append((cur, at, CAM[at + 2], CAM[at + 3], CAM[at + 4] + 256 * CAM[at + 5], CAM[at + 6]))
            cur = None
    return number, part, alts


CAM_IFACE, CAM_PART, CAM_ALTS = camera_streaming()
assert CAM_PART == (124, 1059) and len(CAM_ALTS) == 6
PART = CAM[CAM_PART[0]:CAM_PART[1]]


# ====================================================================================
# The rules, as the requests say them
# ====================================================================================

# ---- step 01 -----------------------------------------------------------------------

def doubt01(field):
    """Request 01's own example says 0x2000 is refused -5 "(size 0, bits 12..11 are 2)"; by its rule bits
    12..11 of 0x2000 are 0 and the field is accepted. Fields like it (no size, no bits 12..11, a bit above
    them) are not asserted."""
    return 0 <= field <= 65535 and field & 0x7FF == 0 and (field >> 11) & 3 == 0 and field >> 13 != 0


def packet_split(field, m):
    if len(m) < 2:
        return -7
    if field < 0 or field > 65535:
        return -1
    size = field % 2048
    extra = (field // 2048) % 4
    if size > 1024:
        return -2
    if extra == 3:
        return -4
    if size == 0 and extra != 0:
        return -5
    if doubt01(field):
        raise Unclear("01: a bit above 12 with no size and no count")
    m[0] = size
    m[1] = extra + 1
    return 0


# ---- step 02 -----------------------------------------------------------------------

def video_alternates(b, n, m0):
    """Answers a list of outcomes (answer, m after); more than one where the request leaves it open."""
    def refuse(codes):
        return [(c, list(m0)) for c in codes]

    def accept(number, outs):
        m = list(m0)
        m[0] = number
        for k, rec in enumerate(outs):
            m[1 + 5 * k:6 + 5 * k] = rec
        return [(len(outs), m)]

    def broken(codes, number, outs):
        # A refusal met after an alternate was taken: the request says "met before the answer" and does not
        # say whether the alternates before it are an answer. Both are accepted; a refusal writes nothing.
        # (settled in the request, section 53: a refusal, the alternates before it are not an answer)
        return refuse(codes)

    if len(m0) < 1:
        return refuse([-7])
    if len(m0) < 6:
        return refuse([-8])
    # the header, as usb_desc.config_head's comment says it
    if n < 0 or n > len(b):
        return refuse([-1])
    if n < 9:
        return refuse([-2])
    if b[0] < 9:
        return refuse([-3])
    if b[1] != 2:
        return refuse([-4])
    total = b[2] + 256 * b[3]
    if total < 9:
        return refuse([-5])
    count = min(total, n)
    cut = n < total
    room = (len(m0) - 1) // 5
    number = None
    pending = None
    outs = []
    at = 0
    while at < count:
        left = count - at
        if left < 2 or b[at] < 2 or at + b[at] > count:
            under2 = b[at] < 2
            # cut short, and the descriptor runs past the cut: the request gives -9 (rule 3) and -12 (rule 5)
            codes = [-9] if (under2 or not cut) else [-12]
            return broken(codes, number, outs)
        l, t = b[at], b[at + 1]
        if t == 4:
            if l < 4:
                return broken([-10], number, outs)
            if l < 9:
                raise Unclear("02: an interface descriptor of 4 to 8 bytes")
            pending = None
            if b[at + 5] == 0x0E and b[at + 6] == 2:
                if number is None:
                    if b[at + 3] != 0:
                        raise Unclear("02: the first streaming interface descriptor is not alternate 0")
                    number = b[at + 2]
                elif b[at + 2] == number and b[at + 3] != 0:
                    pending = b[at + 3]
        elif t == 5:
            if l < 7:
                return broken([-10], number, outs)
            field = b[at + 4] + 256 * b[at + 5]
            two = [0, 0]
            try:
                refused = packet_split(field, two) < 0
            except Unclear:
                raise Unclear("02: a packet field step 01 leaves open")
            if pending is None:
                if refused:
                    raise Unclear("02: a refused packet field on an endpoint that is not an alternate's")
            else:
                if refused:
                    return broken([-10], number, outs)
                if b[at + 3] & 3 != 1 or b[at + 2] & 0x80 == 0:
                    raise Unclear("02: an alternate's endpoint that is not isochronous in")
                outs.append([pending, b[at + 2], b[at + 3], field % 2048, b[at + 6]])
                pending = None
                if len(outs) == room:
                    return accept(number, outs)
        at += l
    if cut:
        return refuse([-12])
    if number is None:
        return refuse([-11])
    if not outs:
        raise Unclear("02: a streaming interface and no alternate with an endpoint")
    return accept(number, outs)


# ---- step 03 -----------------------------------------------------------------------

def le32(c, at):
    return c[at] + (c[at + 1] << 8) + (c[at + 2] << 16) + (c[at + 3] << 24)


def formats(c, n, mlen):
    """Answers (refusal or None, records, clean). A record is ("format", index, subtype, frames) or
    ("frame", format index, frame index, width, height, max buffer, default interval, [intervals]).
    `clean` is true when nothing can have been written before a refusal (it was at the first item).
    The count of numbers a frame takes is not settled by the request (it says eight and names seven), so
    the room of m is judged by the caller of this function (see need03)."""
    if n < 0 or n > len(c):
        return -1, [], True
    recs = []
    cur = None
    at = 0
    first = True
    while at < n:
        l = c[at]
        if l < 3 or at + l > n:
            return -2, recs, first
        t, st = c[at + 1], c[at + 2]
        if t == 0x24 and st in (4, 6):
            if l < 5:
                raise Unclear("03: a format descriptor shorter than its bytes 3 and 4")
            cur = ["format", c[at + 3], st, 0]
            recs.append(cur)
        elif t == 0x24 and st in (5, 7):
            if cur is None:
                return -2, recs, first
            if l < 9:
                raise Unclear("03: a frame descriptor too short to hold its width and height")
            w = c[at + 5] + 256 * c[at + 6]
            h = c[at + 7] + 256 * c[at + 8]
            if w == 0 or h == 0:
                return -3, recs, first
            if l < 26:
                if at + 25 >= n:
                    raise Unclear("03: a frame shorter than 26 bytes whose byte 25 is outside the part")
                return -4, recs, first
            kind = c[at + 25]
            k = 3 if kind == 0 else kind
            if l < 26 + 4 * k:
                return -4, recs, first
            recs.append(["frame", cur[1], c[at + 3], w, h, le32(c, at + 17), le32(c, at + 21),
                         [le32(c, at + 26 + 4 * i) for i in range(k)]])
            cur[3] += 1
        at += l
        first = False
    return None, recs, True


def need03(recs):
    """(numbers written with seven numbers a frame, frames)."""
    a = 0
    nf = 0
    for r in recs:
        if r[0] == "format":
            a += 4
        else:
            a += 7 + len(r[7])
            nf += 1
    return a, nf


# ---- step 04 -----------------------------------------------------------------------

def rate(width, height, interval, bpp, max_frame, m):
    if len(m) < 2:
        return -7
    if interval <= 0:
        return -1
    if width <= 0 or height <= 0:
        return -2
    if bpp < 0:
        return -3
    if bpp == 0 and max_frame <= 0:
        return -5
    size = max_frame if bpp == 0 else width * height * bpp
    fps = 10000000 // interval
    if size * fps >= 2 ** 63 or (bpp == 0 and width * height >= 2 ** 62):
        raise Unclear("04: numbers whose product does not fit a 64-bit int")
    if size > TWO31 or size * fps > TWO31:
        return -4
    m[0] = size * fps
    m[1] = fps
    return 0


# ---- step 05 -----------------------------------------------------------------------

def microframe_bytes(alt, packet, trans):
    if packet < 0 or packet > 1024:
        return -1
    if trans < 1 or trans > 3:
        return -2
    if alt == 0:
        return 0
    if packet == 0:
        return -3
    return packet * trans


# ---- step 08 -----------------------------------------------------------------------

def probe_write(p, length, fmt, frm, interval):
    if length < 26 or length > 34:
        return -1
    if length > len(p):
        return -2
    if fmt < 0 or frm < 0:
        raise Unclear("08: an index under 0 (the request refuses 0 and over 255)")
    if fmt == 0 or fmt > 255:
        return -3
    if frm == 0 or frm > 255:
        return -4
    if interval < 0 or interval > 2 ** 32 - 1:
        return -5
    p[0:8] = [1, 0, fmt, frm] + list(interval.to_bytes(4, "little"))
    return 0


# ---- step 10 -----------------------------------------------------------------------

def next_step(done, for_step, ok):
    if done < -1 or done > 3:
        return -1
    if for_step != done + 1:
        return -2
    if ok != 0 and ok != 1:
        return -3
    if ok == 0:
        return 4
    if for_step == 3:
        return 4
    if for_step > 3:
        raise Unclear("10: step 4 succeeded (done 3): the request names steps 0 to 3 only")
    return for_step + 1


# ---- step 11 -----------------------------------------------------------------------

def header(p, n, m):
    if n < 0 or n > len(p):
        return -1
    if n < 1 or p[0] < 2 or p[0] > n:
        return -2
    flags = p[1]
    need = 2 + (4 if flags & 4 else 0) + (6 if flags & 8 else 0)
    if p[0] < need:
        return -3
    if len(m) < 3:
        return -4
    m[0] = 1 if flags & 1 else 0
    m[1] = 1 if flags & 2 else 0
    m[2] = 1 if flags & 0x40 else 0
    return p[0]


# ====================================================================================
# Writing cancho
# ====================================================================================

def num(v):
    if v == MINI:
        return "0 - 9223372036854775807 - 1"
    return str(v) if v >= 0 else "0 - %d" % -v


def sent(i):
    """What a slice of numbers holds before a call: no answer of any function is below zero in m."""
    return -(7001 + 13 * i)


def bsent(i):
    return (i * 37 + 11) % 256


HELPERS = {
    "fill": """fn fill[&m](m: &!m [int]) -> [] int {
    var i = 0;
    while i < len(m) {
        m[i] = 0 - 7001 - 13 * i;
        i = i + 1;
    }
    return 0;
}
""",
    "kept": """// true when every number of m from `from` on is what fill wrote
fn kept[&m](m: &m [int], from: int) -> [] bool {
    var i = from;
    var ok = from >= 0;
    while i < len(m) {
        if m[i] != 0 - 7001 - 13 * i {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}
""",
    "has": """// true when v is one of m[lo..hi)
fn has[&m](m: &m [int], lo: int, hi: int, v: int) -> [] bool {
    var i = lo;
    var ok = false;
    while i < hi && i < len(m) {
        if m[i] == v {
            ok = true;
        }
        i = i + 1;
    }
    return ok;
}
""",
    "bfill": """fn bfill[&p](p: &!p [byte]) -> [] int {
    var i = 0;
    while i < len(p) {
        p[i] = byte_of((i * 37 + 11) % 256);
        i = i + 1;
    }
    return 0;
}
""",
    "bkept": """// true when every byte of p from `from` on is what bfill wrote
fn bkept[&p](p: &p [byte], from: int) -> [] bool {
    var i = from;
    var ok = from >= 0;
    while i < len(p) {
        if int_of(p[i]) != (i * 37 + 11) % 256 {
            ok = false;
        }
        i = i + 1;
    }
    return ok;
}
""",
}


def bytes_fn(name, data, what):
    out = ["// %s" % what, "fn %s[&b](b: &!b [byte]) -> [] int {" % name]
    for i, v in enumerate(data):
        out.append("    b[%d] = byte_of(%d);" % (i, v))
    out.append("    return 0;")
    out.append("}")
    return "\n".join(out) + "\n"


class File:
    def __init__(self, module, step, imports, helpers, extra=""):
        self.module, self.step, self.imports = module, step, imports
        self.helpers, self.extra = helpers, extra
        self.fns = []
        self.cur = None

    def fn(self, name, note=None):
        self.cur = []
        self.fns.append((name, note, self.cur))

    def add(self, *lines):
        self.cur.extend(lines)

    def check(self, terms, per=8):
        """One or more assertions holding all the terms."""
        for i in range(0, len(terms), per):
            self.add("test.assert(%s);" % " && ".join(terms[i:i + per]))

    def text(self):
        out = ["edition 12;", "", "import std.test;"]
        out += ["import %s;" % i for i in self.imports]
        out += ["", "// Held-out test of step %s (%s). Written by judge/oracle.py from the request" % (self.step, self.module),
                "// (set/issues/%s.md): every number here is that script's answer, not a request's." % self.step, ""]
        for h in self.helpers:
            out.append(HELPERS[h])
        if self.extra:
            out.append(self.extra)
        for name, note, lines in self.fns:
            if note:
                out += ["// " + ln for ln in note.split("\n")]
            out.append("fn test_%s() -> [] int {" % name)
            out += ["    " + ln for ln in lines]
            out.append("    return 0;")
            out.append("}")
            out.append("")
        return "\n".join(out)

    def asserts(self):
        return sum(ln.count("test.assert(") for _, _, lines in self.fns for ln in lines)

    def name(self):
        return "%s_proof%s_test.cho" % (self.module, self.step)


def m_terms(after, var="m"):
    """The numbers written, by name, and everything after them as fill left it."""
    hi = 0
    for i, v in enumerate(after):
        if v != sent(i):
            hi = i + 1
    return ["%s[%d] == %s" % (var, i, num(after[i])) for i in range(hi)] + ["kept(%s, %d)" % (var, hi)]


def set_bytes(var, data, base=None):
    """Lines writing data into a slice that holds `base` (or zeros)."""
    out = []
    for i, v in enumerate(data):
        if (base[i] if base is not None and i < len(base) else 0) != v:
            out.append("%s[%d] = byte_of(%d);" % (var, i, v))
    return out


# ====================================================================================
# Step 01
# ====================================================================================

def lcg(seed):
    x = seed
    while True:
        x = (x * 6364136223846793005 + 1442695040888963407) % 2 ** 64
        yield x >> 33


def gen01():
    f = File("uvc_desc", "01", ["uvc_desc"], ["fill", "kept"],
             bytes_fn("cam", CAM, "the bench camera's configuration, 1,155 bytes (in/camera.descriptors.hex)")
             + """
fn psplit[&m](field: int, m: &!m [int]) -> [] int {
    fill(m);
    return uvc_desc.packet_split(field, m);
}
""")

    def one(field, mlen_var="m", mlen=4):
        m = [sent(i) for i in range(mlen)]
        r = packet_split(field, m)
        f.check(["psplit(%s, %s) == %s" % (num(field), mlen_var, num(r))] + m_terms(m, mlen_var))

    f.fn("camera_packet_fields", "The six packet fields of the bench camera, read from its bytes.")
    f.add("region r {", "    let b = alloc_slice[r](1155, byte_of(0));", "    let m = alloc_slice[r](2, 0);", "    cam(b);")
    for setting, at, addr, attr, field, interval in CAM_ALTS:
        m = [sent(0), sent(1)]
        assert packet_split(field, m) == 0
        f.add("    // alternate %d: the endpoint at offset %d" % (setting, at))
        f.add("    test.assert(int_of(b[%d]) + 256 * int_of(b[%d]) == %d);" % (at + 4, at + 5, field))
        f.add("    test.assert(psplit(int_of(b[%d]) + 256 * int_of(b[%d]), m) == 0 && m[0] == %d && m[1] == %d);"
              % (at + 4, at + 5, m[0], m[1]))
    f.add("}")

    edges = [0, 1, 2, 127, 128, 129, 255, 256, 257, 799, 800, 801, 1023, 1024, 1025, 1026, 1536, 2046, 2047,
             2048, 2049, 2050, 3071, 3072, 3073, 3074, 4095, 4096, 4097, 4098, 4896, 5119, 5120, 5121, 5122,
             6143, 6144, 6145, 7167, 7168, 7169, 8191]
    f.fn("accepted_and_refused_fields", "Each side of every boundary of the 13 low bits.")
    f.add("region r {", "    let m = alloc_slice[r](4, 0);")
    n_at = len(f.cur)
    for field in edges:
        one(field)
    f.cur[n_at:] = ["    " + ln for ln in f.cur[n_at:]]
    f.add("}")

    f.fn("order_of_the_refusals", "Two refusals at once: the first in the request's order is answered.")
    f.add("region r {", "    let m = alloc_slice[r](3, 0);")
    n_at = len(f.cur)
    # size over 1,024 with bits 12..11 = 3: -2 before -4; no size with bits 3: -4 before -5
    for field in [0x1C01, 0x1FFF, 0x1E00, 0x1800, 0x1C00, 0x1BFF, 0x0600, 0x0E00, 0x1600, 0x0800, 0x1000, 0x0801, 0x1001]:
        one(field, mlen=3)
    f.cur[n_at:] = ["    " + ln for ln in f.cur[n_at:]]
    f.add("}")

    f.fn("field_outside_16_bits")
    f.add("region r {", "    let m = alloc_slice[r](2, 0);")
    n_at = len(f.cur)
    for field in [-1, -2, -2048, -1024, -65536, 65536, 65537, 65536 + 128, 131072 + 800, 2 ** 32 + 128, MAXI, MAXI - 1, MINI, MINI + 1, 65535, 65534]:
        one(field, mlen=2)
    f.cur[n_at:] = ["    " + ln for ln in f.cur[n_at:]]
    f.add("}")

    f.fn("bits_above_12_are_not_read", "A size with bits 15..13 set: the rule reads bits 10..0 and 12..11 only.")
    f.add("region r {", "    let m = alloc_slice[r](5, 0);")
    n_at = len(f.cur)
    for field in [0x2080, 0xE080, 0x8400, 0xF400, 0xF800, 0xFC00, 0xE401, 0xEC00, 0x3320, 0xD320, 0x4001, 0xA801, 0xB000, 0xE800]:
        one(field, mlen=5)
    f.cur[n_at:] = ["    " + ln for ln in f.cur[n_at:]]
    f.add("}")

    f.fn("m_too_short", "-7 before any reading of the field; nothing written.")
    f.add("region r {", "    let none = alloc_slice[r](0, 0);", "    let one = alloc_slice[r](1, 0);")
    n_at = len(f.cur)
    for field in [128, 0x1400, 0, -1, 65536, 0x0600, 0x1800, 0x1000, MINI, MAXI]:
        for var, ln in (("none", 0), ("one", 1)):
            m = [sent(i) for i in range(ln)]
            r = packet_split(field, m)
            assert r == -7
            f.check(["psplit(%s, %s) == %s" % (num(field), var, num(r)), "kept(%s, 0)" % var])
    f.cur[n_at:] = ["    " + ln for ln in f.cur[n_at:]]
    f.add("}")

    f.fn("a_sample_of_fields", "Two hundred fields drawn by a fixed rule.")
    f.add("region r {", "    let m = alloc_slice[r](2, 0);")
    n_at = len(f.cur)
    g = lcg(1)
    done = 0
    while done < 200:
        field = next(g) % 65536
        if doubt01(field):
            continue
        one(field, mlen=2)
        done += 1
    f.cur[n_at:] = ["    " + ln for ln in f.cur[n_at:]]
    f.add("}")
    return f


# ====================================================================================
# Step 02
# ====================================================================================

def head(total, nif=2):
    return bytes([9, 2, total % 256, total // 256, nif, 1, 0, 0x80, 0xFA])


def cfg(*descs, total=None):
    body = b"".join(descs)
    return head(9 + len(body) if total is None else total) + body


def iface(number, alt, cls=0x0E, sub=2, eps=1):
    return bytes([9, 4, number, alt, eps, cls, sub, 0, 0])


def ep(addr, attr, field, interval, length=7):
    return bytes([length, 5, addr, attr, field % 256, field // 256, interval] + [0] * (length - 7))


def other(length, kind, fillv=0xA5):
    return bytes([length, kind] + [fillv] * (length - 2))


def gen02():
    f = File("uvc_desc", "02", ["uvc_desc"], ["fill", "kept"],
             bytes_fn("cam", CAM, "the bench camera's configuration, 1,155 bytes (in/camera.descriptors.hex)"))
    seen = {"unclear": 0}

    def case(data, n=None, mlen=31, blen=None, tailv=0, base=None, note=None, want=None):
        """One call. `data` is written at the start of a slice of `blen` bytes (the rest hold `tailv`)."""
        if n is None:
            n = len(data)
        if blen is None:
            blen = len(data)
        b = list(data) + [tailv] * (blen - len(data))
        m0 = [sent(i) for i in range(mlen)]
        outs = video_alternates(b, n, m0)
        if want is not None:
            assert [o[0] for o in outs] == want, (note, [o[0] for o in outs], want)
        if note:
            f.add("// " + note)
        f.add("region r {")
        f.add("    let b = alloc_slice[r](%d, byte_of(%d));" % (blen, tailv))
        if base is not None:
            f.add("    cam(b);")
            lines = set_bytes("b", data, base)
        else:
            lines = ["b[%d] = byte_of(%d);" % (i, v) for i, v in enumerate(data) if v != tailv]
        f.add(*["    " + ln for ln in lines])
        f.add("    let m = alloc_slice[r](%d, 0);" % mlen)
        f.add("    fill(m);")
        call = "uvc_desc.video_alternates(b, %s, m)" % num(n)
        if len(outs) == 1:
            r, after = outs[0]
            terms = ["%s == %s" % (call, num(r))] + m_terms(after)
            for i in range(0, len(terms), 8):
                f.add("    test.assert(%s);" % " && ".join(terms[i:i + 8]))
        else:
            seen["unclear"] += 1
            f.add("    // the request leaves this open: any of these, and nothing else")
            f.add("    let got = %s;" % call)
            alts = []
            for r, after in outs:
                alts.append("(" + " && ".join(["got == %s" % num(r)] + m_terms(after)) + ")")
            f.add("    test.assert(%s);" % " || ".join(alts))
        f.add("}")
        return outs

    cam = list(CAM)

    # ---- the camera -----------------------------------------------------------------
    f.fn("camera_all_six", "The bench camera: interface %d, six alternates." % CAM_IFACE)
    outs = case(cam, base=cam, mlen=31, want=[6])
    after = outs[0][1]
    assert after[0] == CAM_IFACE
    for k, (setting, at, addr, attr, field, interval) in enumerate(CAM_ALTS):
        assert after[1 + 5 * k:6 + 5 * k] == [setting, addr, attr, field % 2048, interval]
    case(cam, base=cam, mlen=40, want=[6], note="room for more: the numbers after the sixth alternate are left")
    case(cam, base=cam, mlen=32, want=[6])

    f.fn("camera_in_a_shorter_m", "m holds fewer alternates: what fits is written, and that is the answer.")
    for mlen, k in [(6, 1), (7, 1), (10, 1), (11, 2), (15, 2), (16, 3), (21, 4), (26, 5), (30, 5)]:
        case(cam, base=cam, mlen=mlen, want=[k])

    f.fn("camera_in_a_longer_slice", "The bytes after the configuration's total length are not the configuration.")
    case(cam, base=cam, n=1155, blen=1200, tailv=255, want=[6], note="n is the total; the slice is longer")
    case(cam, base=cam, n=1200, blen=1200, tailv=255, want=[6], note="n is past the total: the walk ends at the total")
    case(cam, base=cam, n=1200, blen=1200, tailv=0, want=[6])
    case(cam, base=cam, n=1157, blen=1157, tailv=1, want=[6])

    f.fn("m_too_short", "-7 for no number at all, -8 for no room for one alternate; before the header is read.")
    for mlen in range(0, 6):
        case(cam, base=cam, mlen=mlen, want=[-7 if mlen == 0 else -8])
    case(cam, base=cam, n=-1, mlen=0, want=[-7], note="with a count that is not within the bytes")
    case(cam, base=cam, n=-1, mlen=5, want=[-8])
    case(cam, base=cam, n=4, mlen=0, want=[-7])
    case(cam, base=cam, n=4, mlen=3, want=[-8])
    bad = list(cam)
    bad[1] = 4
    case(bad, base=cam, mlen=0, want=[-7], note="with a header that is refused")
    case(bad, base=cam, mlen=5, want=[-8])
    case([], n=0, mlen=0, want=[-7])
    case([], n=0, mlen=1, want=[-8])

    f.fn("header_refused", "The answer of usb_desc.config_head, as it is; nothing written.")
    case(cam, base=cam, n=-1, want=[-1])
    case(cam, base=cam, n=1156, want=[-1])
    case(cam, base=cam, n=MAXI, want=[-1])
    case(cam, base=cam, n=MINI, want=[-1])
    case(cam, base=cam, n=8, want=[-2])
    case(cam, base=cam, n=0, want=[-2])
    case([], n=0, want=[-2])
    case([], n=1, want=[-1])
    for v in (8, 0, 2):
        bad = list(cam)
        bad[0] = v
        case(bad, base=cam, want=[-3])
    for v in (4, 0, 1, 3, 0x24):
        bad = list(cam)
        bad[1] = v
        case(bad, base=cam, want=[-4])
    for lo, hi in ((8, 0), (0, 0)):
        bad = list(cam)
        bad[2], bad[3] = lo, hi
        case(bad, base=cam, want=[-5])
    bad = list(cam)
    bad[0], bad[1], bad[2], bad[3] = 8, 4, 0, 0
    case(bad, base=cam, n=8, want=[-2], note="several at once: the first of config_head's own order")
    case(bad, base=cam, want=[-3])
    bad[0] = 9
    case(bad, base=cam, want=[-4])

    # ---- hand-made configurations ---------------------------------------------------
    VC = iface(0, 0, 0x0E, 1) + other(13, 0x24) + ep(0x83, 3, 16, 6) + other(5, 0x25)

    f.fn("smallest_configuration")
    case(cfg(iface(1, 0, eps=0), iface(1, 1), ep(0x81, 5, 0x0080, 1)), mlen=6, want=[1])
    case(cfg(iface(1, 0, eps=0), iface(1, 1), ep(0x81, 5, 0x0080, 1)), mlen=13, want=[1])
    case(cfg(iface(0, 0, eps=0), iface(0, 1), ep(0x81, 5, 0x0080, 1)), mlen=9, want=[1], note="interface number 0")

    f.fn("each_number_from_its_own_byte", "Settings that are not 1, 2, 3; each endpoint byte different.")
    c = cfg(other(8, 0x0B), VC,
            iface(7, 0, eps=0), other(14, 0x24), other(11, 0x24), other(30, 0x24),
            iface(7, 2), other(2, 0x30), ep(0x82, 0x05, 0x1320, 4),
            iface(7, 5), ep(0x8F, 0x0D, 0x0C00, 16), other(5, 0x25),
            iface(7, 9), other(6, 0x24), other(3, 0x41), ep(0x81, 0x09, 0x0001, 2, length=9),
            iface(7, 255), ep(0xFE, 0x01, 0x1400, 255))
    outs = case(c, mlen=24, want=[4])
    assert outs[0][1][:21] == [7, 2, 0x82, 5, 800, 4, 5, 0x8F, 13, 1024, 16, 9, 0x81, 9, 1, 2, 255, 0xFE, 1, 1024, 255]
    case(c, mlen=16, want=[3])
    case(c, mlen=20, want=[3])
    case(c, mlen=21, want=[4])

    f.fn("which_endpoint_is_an_alternates", "The first type-5 after the interface and before the next interface.")
    c = cfg(ep(0x81, 5, 0x0040, 1),                      # an endpoint before any interface: skipped
            VC,
            iface(1, 0, eps=1), ep(0x81, 5, 0x0010, 1),   # alternate 0 with an endpoint: not written
            iface(1, 1), ep(0x81, 5, 0x0080, 1), ep(0x82, 5, 0x0100, 2),   # the second endpoint is not read
            iface(1, 2, eps=0),                           # no endpoint: not written
            iface(2, 0, 0x01, 1), ep(0x84, 5, 0x0200, 3),  # another interface's endpoint
            iface(1, 3), other(4, 0x24), ep(0x81, 5, 0x0320, 1),
            iface(1, 0, eps=1), ep(0x81, 5, 0x0011, 1),   # alternate 0 again
            iface(1, 4), ep(0x81, 5, 0x0400, 1))
    outs = case(c, mlen=31, want=[3])
    assert outs[0][1][:16] == [1, 1, 0x81, 5, 128, 1, 3, 0x81, 5, 800, 1, 4, 0x81, 5, 1024, 1]
    case(c, mlen=11, want=[2])

    f.fn("which_interface_is_the_streaming_one", "Class 0x0E and subclass 2, the first found; alternates share its number.")
    c = cfg(iface(0, 0, 0x0E, 1), ep(0x83, 3, 16, 6),
            iface(1, 0, 0xFF, 2, eps=0), iface(1, 1, 0xFF, 2), ep(0x85, 5, 0x0040, 1),     # class not 0x0E
            iface(2, 0, 0x0E, 3, eps=0), iface(2, 1, 0x0E, 3), ep(0x86, 5, 0x0041, 1),     # subclass not 2
            iface(3, 0, 0x02, 0x0E, eps=0), iface(3, 1, 0x02, 0x0E), ep(0x87, 5, 0x0042, 1),   # the two exchanged
            iface(4, 0, eps=0),                                                           # the streaming interface
            iface(4, 1), ep(0x81, 5, 0x0080, 1),
            iface(5, 0, eps=0), iface(5, 1), ep(0x82, 5, 0x0100, 1),                       # a second streaming interface
            iface(4, 2), ep(0x81, 5, 0x0200, 1),
            iface(4, 3, 0x0E, 1), ep(0x81, 5, 0x0300, 1),                                 # number 4, not streaming
            iface(4, 3, 0xFF, 2), ep(0x81, 5, 0x0301, 1),
            iface(5, 2), ep(0x82, 5, 0x0101, 1),
            iface(4, 6), ep(0x81, 5, 0x0400, 1))
    outs = case(c, mlen=36, want=[3])
    assert outs[0][1][:16] == [4, 1, 0x81, 5, 128, 1, 2, 0x81, 5, 512, 1, 6, 0x81, 5, 1024, 1]

    f.fn("total_length_under_n", "The walk ends at the header's total length: what lies after it is not read.")
    good = cfg(VC, iface(1, 0, eps=0), iface(1, 1), ep(0x81, 5, 0x0080, 1), iface(1, 2), ep(0x81, 5, 0x1320, 1))
    for tail in ([0, 0, 0, 0], [1], [9, 4, 1], [3, 5, 0x81], list(iface(1, 3) + ep(0x81, 5, 0x0400, 1)), list(ep(0x81, 5, 0x1800, 1)), [200, 0x24]):
        case(list(good) + tail, mlen=31, want=[2])

    f.fn("packet_field", "Bits 10..0 are written; a field step 01 refuses is a broken descriptor, -10.")
    for field, want in [(0x0001, [1]), (0x0400, [1]), (0x0C00, [1]), (0x1400, [1]), (0x13FF, [1]), (0x0801, [1]), (0x0000, [1]),
                        (0x0401, [-10]), (0x0600, [-10]), (0x07FF, [-10]), (0x1401, [-10]), (0x1800, [-10]), (0x1801, [-10]),
                        (0x1C00, [-10]), (0x0800, [-10]), (0x1000, [-10])]:
        case(cfg(VC, iface(1, 0, eps=0), iface(1, 1), ep(0x81, 5, field, 1)), mlen=11, want=want)

    f.fn("no_streaming_interface", "-11.")
    case(cfg(), want=[-11], note="a header and nothing else")
    case(cfg(VC), want=[-11])
    case(cfg(VC, iface(1, 0, 0x0E, 1, eps=0), iface(1, 1, 0x0E, 3), ep(0x81, 5, 0x0080, 1)), want=[-11])
    case(cfg(iface(1, 0, 0x0F, 2, eps=0), iface(1, 1, 0x0F, 2), ep(0x81, 5, 0x0080, 1)), want=[-11])
    case(cfg(iface(1, 0, 0x02, 0x0E, eps=0), iface(1, 1, 0x02, 0x0E), ep(0x81, 5, 0x0080, 1)), want=[-11])
    case(cfg(ep(0x81, 5, 0x0080, 1), other(9, 0x24), ep(0x82, 5, 0x0100, 1)), want=[-11])
    case(cfg(VC) + bytes([0, 0, 9, 4, 1, 0, 0, 0x0E, 2, 0, 0]), want=[-11], note="a streaming interface after the total length")

    f.fn("broken_descriptor_before_any_alternate", "-9: a length under 2, or one running past the count. Nothing written.")
    S0 = iface(1, 0, eps=0)
    A1 = iface(1, 1) + ep(0x81, 5, 0x0080, 1)
    for brk in (bytes([0, 5]), bytes([1, 4]), bytes([0, 0, 0, 0]), bytes([1])):
        case(cfg(brk, VC, S0, A1), want=[-9], note="before the streaming interface")
        case(cfg(VC, brk, S0, A1), want=[-9])
        case(cfg(VC, S0, brk, A1), want=[-9], note="after the streaming interface, before its first alternate")
        case(cfg(VC, S0, iface(1, 1), brk, ep(0x81, 5, 0x0080, 1)), want=[-9], note="between an alternate and its endpoint")
        case(cfg(VC, brk), want=[-9], note="and no streaming interface after it: -9 is met first, not -11")
    case(cfg(VC, bytes([10, 0x24, 1, 2, 3])), want=[-9], note="runs past the count, no streaming interface")
    case(cfg(VC, S0, bytes([9, 4, 1, 1, 1, 0x0E, 2, 0])), want=[-9], note="an interface descriptor one byte short of its length")
    case(cfg(VC, S0, iface(1, 1), bytes([7, 5, 0x81, 5, 0x80, 0])), want=[-9], note="an endpoint one byte short of its length")
    case(cfg(VC, S0, bytes([9])), want=[-9], note="one byte left")
    case(cfg(VC, bytes([2])), want=[-9])
    case(cfg(bytes([0])), want=[-9])
    case(cfg(VC, S0, iface(1, 1), bytes([255, 5, 0x81, 5, 0x80, 0, 1])), want=[-9])
    case(cfg(bytes([0, 0]), total=11) + bytes(S0 + A1), want=[-9], note="broken inside the total, sound after it")

    f.fn("short_interface_or_endpoint_before_any_alternate", "-10: a type-4 under 4 bytes, a type-5 under 7. Nothing written.")
    for brk in (bytes([2, 4]), bytes([3, 4, 1]), bytes([2, 5]), bytes([3, 5, 0x81]), bytes([6, 5, 0x81, 5, 0x80, 0])):
        case(cfg(brk, VC, S0, A1), want=[-10], note="before any interface")
        case(cfg(VC, brk, S0, A1), want=[-10])
        case(cfg(VC, S0, brk, A1), want=[-10])
        case(cfg(VC, brk), want=[-10], note="and no streaming interface: -10 is met first, not -11")
    for l in (2, 3, 4, 5, 6):
        case(cfg(VC, S0, iface(1, 1), bytes([l, 5, 0x81, 5, 0x80, 0][:l]), A1), want=[-10], note="the alternate's own endpoint, %d bytes" % l)
    case(cfg(VC, S0, iface(1, 1), bytes([7, 5, 0x81, 5, 0x80, 0, 1])), want=[1], note="seven bytes: taken")
    case(cfg(VC, S0, iface(1, 1), bytes([8, 5, 0x81, 5, 0x80, 0, 1, 0])), want=[1])

    f.fn("first_refusal_met_in_the_walk", "Of two broken descriptors the one met first is answered.")
    case(cfg(VC, bytes([3, 5, 0x81]), bytes([0, 0]), S0, A1), want=[-10])
    case(cfg(VC, bytes([2, 4]), bytes([1])), want=[-10])
    case(cfg(VC, bytes([4, 0x24, 0, 0]), bytes([0, 0]), bytes([3, 5, 0x81]), S0, A1), want=[-9])
    case(cfg(VC, S0, iface(1, 1), ep(0x81, 5, 0x0600, 1), bytes([0, 0])), want=[-10])
    case(cfg(VC, S0, bytes([0, 0]), iface(1, 1), ep(0x81, 5, 0x0600, 1)), want=[-9])
    case(cfg(bytes([0, 0]), VC, S0, A1), mlen=5, want=[-8], note="m is judged before the walk")
    case(cfg(bytes([0, 0]), VC, S0, A1), mlen=0, want=[-7])
    bad = list(cfg(bytes([0, 0]), VC, S0, A1))
    bad[1] = 3
    case(bad, want=[-4], note="the header is judged before the walk")

    f.fn("broken_after_an_alternate",
         "A broken descriptor met after an alternate was taken, with room left in m: the refusal, nothing written.")
    A2 = iface(1, 2) + ep(0x81, 5, 0x0100, 1)
    case(cfg(VC, S0, A1, bytes([0, 0]), A2), want=[-9])
    case(cfg(VC, S0, A1, A2, bytes([1])), want=[-9])
    case(cfg(VC, S0, A1, A2, bytes([9, 4, 1, 3])), want=[-9])
    case(cfg(VC, S0, A1, bytes([3, 5, 0x81]), A2), want=[-10])
    case(cfg(VC, S0, A1, bytes([2, 4]), A2), want=[-10])
    case(cfg(VC, S0, A1, iface(1, 2), ep(0x81, 5, 0x1800, 1)), want=[-10])
    case(cfg(VC, S0, A1, A2, iface(1, 3), ep(0x81, 5, 0x0401, 1)), want=[-10])

    f.fn("cut_short",
         "A configuration cut short (n under the header's total length): the walk reaching the cut is -12,\n"
         "nothing written; a length under 2 before it is -9; m full before the cut is the answer.")
    case(cam, base=cam, n=1103, blen=1155, want=[-12], note="the camera, cut inside the third alternate's endpoint")
    case(cam[:1103], n=1103, want=[-12], note="the same, and the slice ends at the cut")
    case(cam, base=cam, n=1091, blen=1155, want=[-12], note="cut between two descriptors, after the second alternate")
    case(cam, base=cam, n=30, blen=1155, want=[-12], note="cut inside a descriptor before the streaming interface")
    case(cam[:30], n=30, want=[-12])
    case(cam, base=cam, n=26, blen=1155, want=[-12], note="cut between two descriptors before the streaming interface")
    case(cam[:9], n=9, want=[-12])
    case(cam, base=cam, n=1103, blen=1155, mlen=11, want=[2], note="m full at the second alternate, before the cut")
    case(cam, base=cam, n=1103, blen=1155, mlen=16, want=[-12], note="room for a third: the cut is reached")
    case(cam, base=cam, n=1155, blen=1155, mlen=31, want=[6], note="not cut: all six")
    cz = list(cam[:1091]) + [0, 0]
    case(cz, n=1093, want=[-9], note="cut, and a length under 2 before the cut: -9")
    case(cz, n=1093, mlen=11, want=[2], note="the same with m full before it")
    case(cfg(VC, S0, A1, A2, bytes([0, 0])), mlen=16, want=[-9], note="not cut, room for a third: the broken descriptor is met")
    case(cam, base=cam, n=1100, blen=1155, mlen=6, want=[1], note="cut after m is full: the first alternate is whole before the cut")

    f.fn("nothing_is_read_after_m_is_full", "The walk stops when m is full: a broken descriptor after that is not met.")
    for mlen in (6, 8, 10):
        case(cfg(VC, S0, A1, A2, bytes([0, 0])), mlen=mlen, want=[1])
        case(cfg(VC, S0, A1, A2, bytes([3, 5, 0x81])), mlen=mlen, want=[1])
        case(cfg(VC, S0, A1, A2, iface(1, 3), ep(0x81, 5, 0x1800, 1)), mlen=mlen, want=[1])
    case(cfg(VC, S0, A1, A2, iface(1, 3), ep(0x81, 5, 0x0400, 1), bytes([1])), mlen=11, want=[2])
    return f, seen


# ====================================================================================
# Step 03
# ====================================================================================

def fmt_mjpeg(index, nframes=1):
    return bytes([11, 0x24, 6, index, nframes, 1, 1, 0, 0, 0, 0])


def fmt_yuy2(index, nframes=1):
    return bytes([27, 0x24, 4, index, nframes]) + bytes(range(100, 116)) + bytes([16, 1, 0, 0, 0, 0])


def frame(sub, index, w, h, maxbuf, defint, intervals, kind=None, length=None, pad=0xEE):
    kind = len(intervals) if kind is None else kind
    body = bytes([0x24, sub, index, 0, w % 256, w // 256, h % 256, h // 256])
    body += (1000).to_bytes(4, "little") + (2000).to_bytes(4, "little")
    body += maxbuf.to_bytes(4, "little") + defint.to_bytes(4, "little") + bytes([kind])
    for iv in intervals:
        body += iv.to_bytes(4, "little")
    if length is None:
        length = 1 + len(body)
    body = body[:length - 1] + bytes([pad] * (length - 1 - len(body)))
    return bytes([length]) + body


def gen03(strict):
    f = File("uvc_desc", "03", ["uvc_desc"], ["fill", "kept"] + ([] if strict else ["has"]),
             bytes_fn("part", PART, "the class part of the bench camera's streaming interface: bytes %d to %d of its configuration,\n// %d bytes (in/camera.descriptors.hex)" % (CAM_PART[0], CAM_PART[1], len(PART))))

    def case(data, n=None, mlen=None, clen=None, tailv=0, note=None, want=None, extra=6, part=False):
        if n is None:
            n = len(data)
        if clen is None:
            clen = len(data)
        c = list(data) + [tailv] * (clen - len(data))
        refusal, recs, clean = formats(c, n, None)
        a, nf = need03(recs)
        if refusal is None:
            if mlen is None:
                mlen = a + nf + extra
            if mlen < a:
                refusal, clean = -7, False
            elif nf > 0 and mlen < a + nf and not strict:
                raise Unclear("03: m between the two counts of a frame's numbers")
        elif mlen is None:
            mlen = a + nf + extra
        elif mlen < a + nf and refusal != -1:
            raise Unclear("03: a short m and another refusal in another item")
        if want is not None:
            assert refusal == want, (note, refusal, want)
        if note:
            f.add("// " + note)
        f.add("region r {")
        f.add("    let c = alloc_slice[r](%d, byte_of(%d));" % (clen, tailv))
        if part:
            f.add("    part(c);")
            f.add(*["    " + ln for ln in set_bytes("c", data, PART)])
        else:
            f.add(*["    c[%d] = byte_of(%d);" % (i, v) for i, v in enumerate(data) if v != tailv])
        f.add("    let m = alloc_slice[r](%d, 0);" % mlen)
        f.add("    fill(m);")
        call = "uvc_desc.formats(c, %s, m)" % num(n)
        if refusal is not None:
            if clean and refusal != -7:
                f.add("    test.assert(%s == %s && kept(m, 0));" % (call, num(refusal)))
            else:
                f.add("    test.assert(%s == %s);" % (call, num(refusal)))
        elif nf == 0 or strict:
            flat = []
            for r in recs:
                if r[0] == "format":
                    flat += [r[1], r[2], r[3], 0]
                else:
                    flat += r[1:7] + [len(r[7])] + r[7]
            after = flat + [sent(i) for i in range(len(flat), mlen)]
            terms = ["%s == %d" % (call, len(flat))] + ["m[%d] == %d" % (i, v) for i, v in enumerate(flat)] + ["kept(m, %d)" % len(flat)]
            for i in range(0, len(terms), 8):
                f.add("    test.assert(%s);" % " && ".join(terms[i:i + 8]))
            assert len(after) == mlen
        else:
            # The request says a frame is "eight numbers" and names seven before the intervals. `s` is 0
            # when seven were written and 1 when eight: both are accepted, and the place of every record
            # follows from it.
            f.add("    let got = %s;" % call)
            f.add("    test.assert(got == %d || got == %d);" % (a, a + nf))
            f.add("    let s = (got - %d) / %d;" % (a, nf))
            f.add("    test.assert(kept(m, got));")
            pos = 0
            j = 0
            for r in recs:
                at = "%d + s * %d" % (pos, j) if j else "%d" % pos

                def ix(k, at=at):
                    return "m[%s + %d]" % (at, k) if k else "m[%s]" % at
                if r[0] == "format":
                    f.add("    test.assert(%s == %d && %s == %d && %s == %d && %s == 0);" % (ix(0), r[1], ix(1), r[2], ix(2), r[3], ix(3)))
                    pos += 4
                else:
                    f.add("    test.assert(%s == %d && %s == %d && %s == %d && %s == %d);" % (ix(0), r[1], ix(1), r[2], ix(2), r[3], ix(3), r[4]))
                    k = len(r[7])
                    lo, hi = "%s + 4" % at, "%s + 7 + s" % at
                    f.add("    test.assert((s == 0 && %s == %d && %s == %d && %s == %d) || (s == 1 && has(m, %s, %s, %d) && has(m, %s, %s, %d) && has(m, %s, %s, %d)));"
                          % (ix(4), r[5], ix(5), r[6], ix(6), k, lo, hi, r[5], lo, hi, r[6], lo, hi, k))
                    terms = ["m[%s + %d + s] == %d" % (at, 7 + i, v) for i, v in enumerate(r[7])]
                    for i in range(0, len(terms), 6):
                        f.add("    test.assert(%s);" % " && ".join(terms[i:i + 6]))
                    pos += 7 + k
                    j += 1
        f.add("}")
        return refusal, recs

    # ---- the camera -----------------------------------------------------------------
    f.fn("camera_class_part", "The bench camera's two formats and twenty frames, each number from its bytes.")
    refusal, recs = case(PART, part=True, want=None, extra=9)
    assert refusal is None
    fm = [r for r in recs if r[0] == "format"]
    assert [(r[1], r[2], r[3]) for r in fm] == [(1, 6, 10), (2, 4, 10)]
    by = {(r[1], r[2]): r for r in recs if r[0] == "frame"}
    # in/camera-descriptors.md, read again here from the bytes
    assert by[(1, 1)][3:6] == [1920, 1080, 4147789] and [10000000 // i for i in by[(1, 1)][7]] == [30, 25, 20, 15, 10, 5]
    assert by[(2, 8)][3:6] == [640, 480, 614400] and [10000000 // i for i in by[(2, 8)][7]] == [30, 25, 20, 15, 10, 5]
    assert by[(2, 9)][3:6] == [320, 240, 153600] and by[(2, 1)][3:5] == [1920, 1080] and by[(2, 1)][7] == [2000000]
    case(PART, part=True, clen=len(PART) + 20, tailv=2, note="the slice is longer than the part: only n bytes are the part")

    f.fn("camera_class_part_refused")
    a, nf = need03(recs)
    case(PART, part=True, mlen=a - 1, want=-7, note="m one short of the fewest numbers the part can take")
    case(PART, part=True, mlen=0, want=-7)
    case(PART, part=True, mlen=3, want=-7)
    case(PART, part=True, n=len(PART) + 1, want=-1)
    case(PART, part=True, n=-1, want=-1)
    case(PART, part=True, n=len(PART) - 1, want=-2, note="the last item runs past n")
    case(PART[26:], want=-2, mlen=40, note="the camera's part from its first frame on: a frame before any format")

    # ---- formats alone: every number of a format's record ---------------------------
    f.fn("formats_without_frames", "Four numbers a format: its index, its subtype, 0 frames, 0. Byte 4 is not the count.")
    case(fmt_mjpeg(1, 5) + fmt_yuy2(2, 9), mlen=8, want=None)
    case(fmt_mjpeg(1, 5) + fmt_yuy2(2, 9), mlen=13, want=None)
    case(fmt_yuy2(255, 0) + fmt_mjpeg(0, 1) + fmt_mjpeg(7, 2), mlen=12, want=None)
    case(fmt_mjpeg(3), mlen=4)
    case(fmt_yuy2(4), mlen=5)
    case(fmt_mjpeg(1, 5) + fmt_yuy2(2, 9), mlen=7, want=-7)
    case(fmt_mjpeg(3), mlen=3, want=-7)
    case(fmt_mjpeg(3), mlen=0, want=-7)
    case(fmt_yuy2(4), mlen=3, want=-7)

    f.fn("items_that_are_skipped", "Another subtype, or a type that is not 0x24, is passed over by its length.")
    skip = [bytes([15, 0x24, 1, 2, 0xA7, 3, 0x81, 0, 4, 2, 1, 1, 1, 0, 0]),      # input header
            bytes([6, 0x24, 0x0D, 1, 1, 4]),                                 # colour
            bytes([10, 0x24, 3, 0, 1, 0x80, 7, 0x38, 4, 0]),                   # still image
            bytes([3, 0x24, 0x10]), bytes([5, 0x24, 0x11, 1, 0]), bytes([4, 0x24, 0, 9]), bytes([3, 0x24, 8]), bytes([3, 0x24, 2]),
            bytes([11, 0x25, 6, 9, 1, 1, 1, 0, 0, 0, 0]),                     # type 0x25 with a format's subtype
            bytes([11, 0x04, 4, 9, 1, 1, 1, 0, 0, 0, 0]),
            bytes([30, 0x25, 5, 1, 0, 0, 0, 0, 0] + [0] * 21),                 # type 0x25 with a frame's subtype, no format, no width
            bytes([9, 0x05, 7, 1, 0, 0, 0, 0, 0]),
            bytes([3, 0x23, 4]), bytes([3, 0x00, 6]), bytes([255, 0x24, 0x0C] + [0x24] * 252)]
    case(b"".join(skip), mlen=6, note="nothing but skipped items: 0 numbers")
    case(b"".join(skip), mlen=0)
    mix = skip[0] + fmt_mjpeg(1) + skip[1] + skip[8] + skip[10] + fmt_yuy2(2) + skip[2] + skip[14] + fmt_mjpeg(9) + skip[11]
    case(mix, mlen=14)
    case(mix, mlen=12)
    case(mix, mlen=11, want=-7)

    f.fn("empty_part", "No bytes: 0 numbers written.")
    case([], n=0, mlen=4)
    case([], n=0, mlen=0)
    case(list(fmt_mjpeg(1)), n=0, mlen=4, note="n is 0 over bytes that hold a format")
    case([0, 0, 0], n=0, mlen=4)

    f.fn("n_not_within_c", "-1, before anything is read; nothing written.")
    for n in (-1, -2, 12, 13, MAXI, MINI):
        case(fmt_mjpeg(1), n=n, mlen=4, want=-1)
    case([], n=1, mlen=4, want=-1)
    case([], n=-1, mlen=0, want=-1, note="with no room in m either: -1 is first")
    case(fmt_mjpeg(1), n=12, mlen=0, want=-1)
    case(bytes([0]), n=2, mlen=0, want=-1)

    # ---- frames ---------------------------------------------------------------------
    f.fn("frames_of_two_formats", "Hand-made frames: one interval, continuous (min, max, step), 57 intervals, bytes after the intervals.")
    big = frame(7, 255, 65535, 1, 0xFFFFFFFF, 0x80000000, [0xFFFFFFFE - i * 0x01010101 for i in range(57)])
    assert len(big) == 254
    two = (fmt_yuy2(3, 9)
           + frame(5, 1, 640, 480, 614400, 333333, [333333])
           + bytes([6, 0x24, 0x0D, 1, 1, 4])
           + frame(5, 2, 1, 65535, 0x01020304, 0x0A0B0C0D, [0x00000001, 0xFF000000, 0x00010000], kind=0)
           + frame(5, 200, 256, 255, 2, 1, [400000, 500000], length=40)
           + fmt_mjpeg(9, 0)
           + big
           + frame(5, 4, 2, 3, 0, 0, [0])            # an uncompressed frame's subtype after an MJPEG format: the last format's
           + frame(7, 5, 320, 240, 5, 6, [7, 8, 9], kind=0, length=38)
           + fmt_mjpeg(10, 3))
    refusal, recs2 = case(two, want=None)
    assert [(r[1], r[3]) for r in recs2 if r[0] == "format"] == [(3, 3), (9, 3), (10, 0)]
    a2, nf2 = need03(recs2)
    case(two, mlen=a2 - 1, want=-7)
    case(two, mlen=a2 + nf2, want=None, note="m with room for exactly the larger count")

    f.fn("one_frame", "A format and one frame, at each boundary of the frame's length.")
    F = fmt_mjpeg(1)
    Y = fmt_yuy2(2)
    case(F + frame(7, 1, 1920, 1080, 4147789, 333333, [333333]), want=None, note="one interval in 30 bytes")
    case(F + frame(7, 1, 1920, 1080, 4147789, 333333, [333333], length=29) + bytes([3, 0x24, 0]), want=-4, note="in 29")
    case(Y + frame(5, 1, 8, 8, 128, 1, [1, 2, 3], kind=0), want=None, note="continuous in 38 bytes")
    case(Y + frame(5, 1, 8, 8, 128, 1, [1, 2, 3], kind=0, length=37) + bytes([3, 0x24, 0]), want=-4, note="in 37")
    case(Y + frame(5, 1, 8, 8, 128, 1, [1, 2, 3], kind=0, length=30) + bytes([3, 0x24, 0]), want=-4, note="continuous is three intervals, not one: 30 is short")
    case(F + frame(7, 1, 8, 8, 128, 1, [1, 2, 3, 4, 5, 6]), want=None, note="six in 50")
    case(F + frame(7, 1, 8, 8, 128, 1, [1, 2, 3, 4, 5, 6], length=49) + bytes([3, 0x24, 0]), want=-4)
    case(F + frame(7, 1, 8, 8, 128, 1, [1, 2], length=34), want=None)
    case(F + frame(7, 1, 8, 8, 128, 1, [1, 2], length=33) + bytes([3, 0x24, 0]), want=-4)
    case(F + frame(7, 1, 8, 8, 128, 1, [1], kind=255, length=255), want=-4, note="255 intervals cannot be in 255 bytes")
    case(F + frame(7, 1, 8, 8, 128, 1, [1], kind=58, length=255), want=-4, note="58 need 258")
    case(F + frame(7, 1, 8, 8, 128, 1, list(range(1, 58)), length=255), want=None, note="57 in 255")
    for l in (26, 27, 28):
        case(F + frame(7, 1, 8, 8, 128, 1, [1], length=l), want=-4, note="%d bytes: byte 25 says one interval" % l)
    for l in (9, 20, 25):
        case(F + frame(7, 1, 8, 8, 128, 1, [1], length=l) + bytes([30, 0x25, 0] + [1] * 27), want=-4,
             note="a frame of %d bytes with a width and a height, and bytes of the part after it" % l)

    f.fn("frame_without_width_or_height", "-3.")
    case(F + frame(7, 1, 0, 8, 128, 1, [1], length=9) + bytes([30, 0x25, 0] + [1] * 27), want=-3, note="a frame of 9 bytes holds its width and height: no width is -3, before its length is -4")
    case(F + frame(7, 1, 8, 0, 128, 1, [1], length=20) + bytes([30, 0x25, 0] + [1] * 27), want=-3)
    case(F + frame(7, 1, 0, 480, 100, 1, [1]), want=-3)
    case(F + frame(7, 1, 640, 0, 100, 1, [1]), want=-3)
    case(F + frame(7, 1, 0, 0, 100, 1, [1]), want=-3)
    case(Y + frame(5, 1, 0, 1, 100, 1, [1, 2, 3], kind=0), want=-3)
    case(Y + frame(5, 1, 256, 0, 100, 1, [1, 2, 3], kind=0), want=-3)
    case(F + frame(7, 1, 256, 1, 100, 1, [1]), want=None, note="a width of 256: the low byte is 0, the width is not")
    case(F + frame(7, 1, 1, 256, 100, 1, [1]), want=None)
    case(F + frame(7, 1, 1, 1, 100, 1, [1]), want=None)

    f.fn("frame_before_any_format", "-2; nothing written.")
    case(frame(7, 1, 640, 480, 100, 1, [1]), want=-2, mlen=30)
    case(frame(5, 1, 640, 480, 100, 1, [1]), want=-2, mlen=30)
    case(skip[0] + skip[1] + frame(5, 1, 640, 480, 100, 1, [1]) + fmt_yuy2(1), want=-2, mlen=30)
    case(skip[8] + skip[9] + frame(7, 1, 640, 480, 100, 1, [1]), want=-2, mlen=30, note="a type-0x25 item with a format's subtype is not a format")

    f.fn("item_length", "-2: under 3, or running past n.")
    for brk in ([0], [1], [2], [0, 0x24, 4], [1, 0x24, 6], [2, 0x24], [2, 0x24, 4, 1, 1], [4, 0x24, 0x0D], [3, 0x24], [12, 0x24, 6, 1, 1, 1, 1, 0, 0, 0, 0],
                [255, 0x24, 5], [3]):
        case(brk, want=-2, mlen=8, note="the first item")
    case(list(fmt_mjpeg(1)) + [0], n=11, want=None, mlen=5, note="n ends the part before a byte that is no item")
    case(list(fmt_mjpeg(1)), n=10, want=-2, mlen=5, note="n one under the first item's length")
    case(list(fmt_mjpeg(1)), n=1, want=-2, mlen=5)
    case(list(fmt_mjpeg(1)), n=2, want=-2, mlen=5)
    for brk in ([0], [2], [2, 0x24], [0, 0, 0], [5, 0x24], [4, 0x24, 0x0D], [9, 0x24, 6, 2, 1, 1, 1, 0]):
        case(skip[1] + skip[2] + bytes(brk), want=-2, mlen=8, note="after two skipped items")
        case(fmt_mjpeg(1) + bytes(brk), want=-2, mlen=8, note="after a format")
    case(fmt_mjpeg(1) + frame(7, 1, 8, 8, 128, 1, [1])[:29], want=-2, mlen=30, note="a frame whose length runs one byte past n")

    f.fn("two_refusals_in_one_item", "The first in the request's order is answered.")
    case(frame(7, 1, 0, 0, 100, 1, [1]), want=-2, mlen=0, note="a frame before any format, with no width: -2")
    case(frame(7, 1, 0, 0, 100, 1, [1], length=29) + bytes([3, 0x24, 0]), want=-2, mlen=0)
    case(F + frame(7, 1, 0, 480, 100, 1, [1, 2], kind=2, length=30) + bytes([3, 0x24, 0]), want=-3, note="no width, and intervals past its length: -3")
    case(F + frame(7, 1, 640, 0, 100, 1, [1], kind=0, length=30) + bytes([3, 0x24, 0]), want=-3)
    case(F + frame(7, 1, 640, 0, 100, 1, [1], length=26) + bytes([3, 0x24, 0]), want=-3)
    case(F + frame(7, 1, 0, 480, 100, 1, [1]), want=-3, mlen=4, note="no width, and m has room for the format alone: -3, not -7")
    case(F + frame(7, 1, 640, 0, 100, 1, [1, 2, 3], kind=0), want=-3, mlen=4)
    case(F + frame(7, 1, 640, 480, 100, 1, [1], length=29) + bytes([3, 0x24, 0]), want=-4, mlen=4, note="intervals past its length, and m has room for the format alone: -4, not -7")
    case(Y + frame(5, 1, 640, 480, 100, 1, [1, 2, 3], kind=0, length=37) + bytes([3, 0x24, 0]), want=-4, mlen=4)
    case(F + frame(7, 1, 640, 480, 100, 1, [1]), want=-7, mlen=4, note="the same frame whole: -7")
    case(F + frame(7, 1, 640, 480, 100, 1, [1]), want=-7, mlen=11)
    return f, recs


# ====================================================================================
# Step 04
# ====================================================================================

def gen04(recs):
    f = File("uvc_budget", "04", ["uvc_budget"], ["fill", "kept"], """fn rate[&m](width: int, height: int, interval: int, bpp: int, max_frame: int, m: &!m [int]) -> [] int {
    fill(m);
    return uvc_budget.rate(width, height, interval, bpp, max_frame, m);
}
""")

    def one(w, h, iv, bpp, mf, var="m", mlen=2, want=None):
        m = [sent(i) for i in range(mlen)]
        r = rate(w, h, iv, bpp, mf, m)
        if want is not None:
            assert r == want, ((w, h, iv, bpp, mf), r, want)
        f.check(["rate(%s, %s, %s, %s, %s, %s) == %s" % (num(w), num(h), num(iv), num(bpp), num(mf), var, num(r))] + m_terms(m, var))
        return r, m

    def block(decls):
        f.add("region r {", *["    " + d for d in decls])
        return len(f.cur)

    def close(n_at):
        f.cur[n_at:] = ["    " + ln for ln in f.cur[n_at:]]
        f.add("}")

    f.fn("camera_frames", "Every frame and interval of the bench camera: YUY2 by its pixels (2 bytes each), MJPEG by its largest picture.")
    at = block(["let m = alloc_slice[r](2, 0);"])
    fsub = {r[1]: r[2] for r in recs if r[0] == "format"}
    seen = set()
    for r in recs:
        if r[0] != "frame":
            continue
        for iv in r[7]:
            bpp = 2 if fsub[r[1]] == 4 else 0
            key = (r[3], r[4], iv, bpp, r[5])
            if key in seen:
                continue
            seen.add(key)
            # an uncompressed frame is given a max_frame that is not its size: it must not be read
            one(r[3], r[4], iv, bpp, r[5] if bpp == 0 else 7, want=0)
    close(at)
    m = [0, 0]
    assert rate(640, 480, 333333, 2, 0, m) == 0 and m == [18432000, 30]
    assert rate(1920, 1080, 333333, 0, 4147789, m) == 0 and m == [124433670, 30]
    assert rate(320, 240, 333333, 2, 0, m) == 0 and m == [4608000, 30]      # in/camera-descriptors.md

    f.fn("frames_a_second_rounded_down")
    at = block(["let m = alloc_slice[r](4, 0);"])
    for iv in (333333, 333334, 400000, 500000, 666666, 1000000, 2000000, 9999999, 10000000, 5000000, 5000001, 4999999, 3333333, 3333334, 1, 2, 3, 7):
        one(1, 1, iv, 1, 0, mlen=4, want=0)
        one(3, 5, iv, 0, 9, mlen=4, want=0)
    close(at)

    f.fn("interval_over_a_second", "No whole frame in a second: the rule gives 0 frames and 0 bytes a second, and no refusal is listed for it.")
    at = block(["let m = alloc_slice[r](2, 0);"])
    for iv in (10000001, 20000000, 2 ** 32, MAXI):
        one(640, 480, iv, 2, 0, want=0)
        one(640, 480, iv, 0, 1000, want=0)
    close(at)

    f.fn("two_to_the_31", "Refused over 2^31, not at it: the picture's bytes, and the bytes a second.")
    at = block(["let m = alloc_slice[r](2, 0);"])
    one(65536, 32768, 10000000, 1, 0, want=0)          # 2^31 bytes, 1 a second
    one(32768, 32768, 10000000, 2, 0, want=0)
    one(65536, 32768, 5000000, 1, 0, want=-4)          # 2^32 a second
    one(65536, 32768, 9999999, 1, 0, want=0)
    one(65536, 32768, 5000001, 1, 0, want=0)
    one(65537, 32768, 10000000, 1, 0, want=-4)
    one(46340, 46340, 10000000, 1, 0, want=0)
    one(46341, 46341, 10000000, 1, 0, want=-4)
    one(2147483648, 1, 10000000, 1, 0, want=0)
    one(2147483649, 1, 10000000, 1, 0, want=-4)
    one(1, 2147483649, 10000000, 1, 0, want=-4)
    one(1, 1, 10000000, 2147483648, 0, want=0)
    one(1, 1, 10000000, 2147483649, 0, want=-4)
    one(1, 1, 10000000, 0, 2147483648, want=0)
    one(1, 1, 10000000, 0, 2147483649, want=-4)
    one(1, 1, 10000000, 0, 2 ** 32, want=-4)
    one(1, 1, 5000000, 0, 1073741824, want=0)          # 2 a second, 2^30
    one(1, 1, 5000000, 0, 1073741825, want=-4)
    one(1, 1, 333333, 0, 71582788, want=0)             # 30 a second
    one(1, 1, 333333, 0, 71582789, want=-4)
    one(107, 1, 1, 2, 0, want=0)                       # ten million a second
    one(215, 1, 1, 1, 0, want=-4)
    one(1, 1, 1, 0, 214, want=0)
    one(1, 1, 1, 0, 215, want=-4)
    one(100000, 100000, 333333, 4, 0, want=-4)
    one(1920, 1080, 333333, 2, 0, want=0)
    one(1920, 1080, 333333, 40, 0, want=-4)
    one(4096, 4096, 100000, 2, 0, want=-4)
    one(1024, 1024, 100000, 2, 0, want=0)
    close(at)

    f.fn("each_refusal", "Each at both sides of its boundary; nothing written.")
    at = block(["let m = alloc_slice[r](3, 0);"])
    for iv in (0, -1, -333333, MINI):
        one(640, 480, iv, 2, 0, mlen=3, want=-1)
        one(640, 480, iv, 0, 100, mlen=3, want=-1)
    one(640, 480, 1, 0, 100, mlen=3, want=0)
    for w, h in ((0, 480), (640, 0), (0, 0), (-1, 480), (640, -1), (-640, -480), (MINI, 1), (1, MINI)):
        one(w, h, 333333, 2, 0, mlen=3, want=-2)
        one(w, h, 333333, 0, 100, mlen=3, want=-2)       # MJPEG too: the rule does not except it
    one(1, 1, 333333, 2, 0, mlen=3, want=0)
    for bpp in (-1, -2, MINI):
        one(640, 480, 333333, bpp, 100, mlen=3, want=-3)
    for mf in (0, -1, -4147789, MINI):
        one(640, 480, 333333, 0, mf, mlen=3, want=-5)
        one(640, 480, 333333, 2, mf, mlen=3, want=0)     # with a bpp above 0 max_frame is not read
        one(640, 480, 333333, 1, mf, mlen=3, want=0)
    one(640, 480, 333333, 0, 1, mlen=3, want=0)
    one(640, 480, 333333, 2, 2 ** 40, mlen=3, want=0)
    one(640, 480, 333333, 2, MAXI, mlen=3, want=0)
    close(at)

    f.fn("order_of_the_refusals", "Two or more at once: the first in the request's order.")
    at = block(["let m = alloc_slice[r](2, 0);"])
    one(0, 0, 0, -1, 0, want=-1)
    one(0, 480, -5, 2, 0, want=-1)
    one(640, 480, 0, -1, 0, want=-1)
    one(640, 480, 0, 0, 0, want=-1)
    one(65537, 32768, 0, 1, 0, want=-1)
    one(0, 480, 333333, -1, 0, want=-2)
    one(640, 0, 333333, 0, 0, want=-2)
    one(0, 0, 333333, 0, -1, want=-2)
    one(0, 1, 333333, 0, 2 ** 32, want=-2)
    one(640, 480, 333333, -1, 0, want=-3)
    one(640, 480, 333333, -1, -1, want=-3)
    one(65537, 32768, 333333, -1, 0, want=-3)
    one(640, 480, 333333, -1, 2 ** 32, want=-3)
    one(65537, 32768, 333333, 0, 0, want=-5)      # the pixels would be over 2^31, but bpp 0 does not read them
    one(65537, 32768, 333333, 0, 100, want=0)
    close(at)

    f.fn("m_too_short", "-7 first, whatever the other numbers are.")
    at = block(["let none = alloc_slice[r](0, 0);", "let one = alloc_slice[r](1, 0);"])
    for args in ((640, 480, 333333, 2, 0), (640, 480, 0, 2, 0), (0, 0, 333333, 2, 0), (640, 480, 333333, -1, 0),
                 (640, 480, 333333, 0, 0), (65537, 32768, 10000000, 1, 0), (0, 0, 0, -1, -1)):
        one(*args, var="none", mlen=0, want=-7)
        one(*args, var="one", mlen=1, want=-7)
    close(at)
    return f


# ====================================================================================
# Step 05
# ====================================================================================

def gen05():
    f = File("uvc_budget", "05", ["uvc_budget", "uvc_desc"], [])

    def one(alt, packet, trans, want=None):
        r = microframe_bytes(alt, packet, trans)
        if want is not None:
            assert r == want
        return "uvc_budget.microframe_bytes(%s, %s, %s) == %s" % (num(alt), num(packet), num(trans), num(r))

    f.fn("camera_alternates", "The bench camera's six alternates: each packet field through step 01, then the product.")
    f.add("region r {", "    let m = alloc_slice[r](2, 0);")
    got = []
    for setting, at, addr, attr, field, interval in CAM_ALTS:
        m = [0, 0]
        assert packet_split(field, m) == 0
        r = microframe_bytes(setting, m[0], m[1])
        got.append(r)
        f.add("    test.assert(uvc_desc.packet_split(%d, m) == 0 && uvc_budget.microframe_bytes(%d, m[0], m[1]) == %d);" % (field, setting, r))
        f.add("    test.assert(%s);" % one(setting, m[0], m[1]))
    f.add("}")
    assert got == [128, 256, 800, 1600, 2400, 3072]     # in/camera-descriptors.md, computed again

    f.fn("every_product", "A non-zero alternate: packet times transactions.")
    for alt in (1, 6, 2, 255):
        for packet in (1, 2, 127, 128, 256, 800, 1023, 1024):
            f.check([one(alt, packet, t) for t in (1, 2, 3)], per=3)

    f.fn("alternate_0", "0 when packet and transactions are in range; their refusals when they are not.")
    for packet in (0, 1, 128, 800, 1024):
        f.check([one(0, packet, t, want=0) for t in (1, 2, 3)], per=3)
    for packet in (-1, 1025, 2048, MINI, MAXI):
        f.check([one(0, packet, t, want=-1) for t in (1, 3, 0, 4)], per=4)
    for trans in (0, 4, -1, MINI, MAXI):
        f.check([one(0, p, trans, want=-2) for p in (0, 1, 1024)], per=3)

    f.fn("packet_out_of_range", "-1: under 0 or over 1,024; before the transactions are judged.")
    for alt in (1, 6, 0):
        for packet in (-1, -128, 1025, 1026, 2047, 65535, MINI, MAXI):
            f.check([one(alt, packet, t, want=-1) for t in (1, 2, 3, 0, 4, -1)], per=6)
    f.check([one(1, 1024, 3, want=3072), one(1, 0, 1, want=-3), one(1, 1, 1, want=1)])

    f.fn("transactions_out_of_range", "-2: under 1 or over 3; before the zero packet is judged.")
    for alt in (1, 6, 3):
        for trans in (0, 4, -1, 5, 255, MINI, MAXI):
            f.check([one(alt, p, trans, want=-2) for p in (0, 1, 800, 1024)], per=4)

    f.fn("zero_packet", "-3 on an alternate that is not 0, with transactions in range.")
    for alt in (1, 2, 6, 7, 255, -1, MAXI, MINI):
        f.check([one(alt, 0, t, want=-3) for t in (1, 2, 3)], per=3)
    f.check([one(-1, 800, 2, want=1600), one(-6, 1024, 3, want=3072), one(MAXI, 1, 1, want=1)])

    f.fn("the_whole_grid", "Every pairing of the numbers around each boundary.")
    for alt in (0, 1, 5):
        for packet in (-1, 0, 1, 1024, 1025):
            f.check([one(alt, packet, t) for t in (-1, 0, 1, 2, 3, 4)], per=6)
    return f


# ====================================================================================
# Step 08
# ====================================================================================

def gen08():
    f = File("uvc_probe", "08", ["uvc_probe"], ["bfill", "bkept"], """fn write[&p](p: &!p [byte], length: int, fmt: int, frm: int, interval: int) -> [] int {
    bfill(p);
    return uvc_probe.probe_write(p, length, fmt, frm, interval);
}
""")
    sizes = {}

    def one(plen, length, fmt, frm, interval, want=None, skip=()):
        var = "p%d" % plen
        sizes[plen] = var
        p = [bsent(i) for i in range(plen)]
        r = probe_write(p, length, fmt, frm, interval)
        if want is not None:
            assert r == want, ((plen, length, fmt, frm, interval), r, want)
        terms = ["write(%s, %s, %s, %s, %s) == %s" % (var, num(length), num(fmt), num(frm), num(interval), num(r))]
        if r == 0:
            terms += ["int_of(%s[%d]) == %d" % (var, i, p[i]) for i in range(8) if i not in skip]
            terms.append("bkept(%s, 8)" % var)
        else:
            assert p == [bsent(i) for i in range(plen)]
            terms.append("bkept(%s, 0)" % var)
        f.check(terms, per=10)
        return p

    def begin(name, note=None):
        f.fn(name, note)
        sizes.clear()
        f.add("region r {")
        return len(f.cur)

    def end(at):
        decls = ["let %s = alloc_slice[r](%d, byte_of(0));" % (v, n) for n, v in sorted(sizes.items())]
        f.cur[at:] = ["    " + ln for ln in decls + f.cur[at:]]
        f.add("}")

    at = begin("block_written", "Eight bytes: the hint 1, the two indices, the interval low byte first. Nothing after byte 7.")
    for plen, length in ((26, 26), (34, 34), (34, 26), (40, 26), (40, 34), (64, 30)):
        one(plen, length, 1, 1, 333334)
        one(plen, length, 2, 10, 400000)
        one(plen, length, 255, 255, 2 ** 32 - 1)
        one(plen, length, 7, 3, 0x01020304)
        one(plen, length, 3, 200, 0)
    end(at)

    at = begin("interval_bytes", "Each byte of the interval on its own, and every camera rate.")
    for iv in (1, 255, 256, 65535, 65536, 16777215, 16777216, 0x80000000, 0xFF000000, 0x00FF0000, 0x0000FF00, 0x12345678, 0x78563412,
               400000, 500000, 666666, 1000000, 2000000, 2 ** 32 - 2):
        one(26, 26, 1, 2, iv)
    end(at)

    at = begin("interval_333333", "The request's own example gives byte 5 as CB in one place and 16 in another: byte 5 is not asserted for this one interval.")
    p = one(26, 26, 1, 1, 333333, skip=(5,))
    assert p[:8] == [1, 0, 1, 1, 0x15, 0x16, 0x05, 0x00]
    one(34, 34, 2, 8, 333333, skip=(5,))
    end(at)

    at = begin("every_length", "26 to 34 are written; the bytes from 8 on are the caller's at every length.")
    for length in range(26, 35):
        one(34, length, 4, 5, 0x0A0B0C0D, want=0)
        one(length, length, 4, 5, 0x0A0B0C0D, want=0)
    end(at)

    at = begin("length_refused", "-1 under 26 or over 34, whatever the slice holds; nothing written.")
    for length in (25, 35, 24, 36, 8, 0, -1, -26, 260, MINI, MAXI):
        one(40, length, 1, 1, 333333, want=-1)
        one(26, length, 1, 1, 333333, want=-1)
        one(0, length, 1, 1, 333333, want=-1)
    end(at)

    at = begin("slice_shorter_than_the_length", "-2; nothing written.")
    for plen, length in ((25, 26), (0, 26), (8, 26), (33, 34), (26, 34), (26, 27), (29, 30), (0, 34), (1, 26)):
        one(plen, length, 1, 1, 333333, want=-2)
    one(26, 26, 1, 1, 400000, want=0)
    one(27, 27, 1, 1, 400000, want=0)
    end(at)

    at = begin("index_refused", "-3 for the format index, -4 for the frame index: 0, or over 255.")
    for fmt in (0, 256, 257, 65536, MAXI):
        one(26, 26, fmt, 1, 333333, want=-3)
    for frm in (0, 256, 257, 65536, MAXI):
        one(26, 26, 1, frm, 333333, want=-4)
    one(26, 26, 1, 255, 400000, want=0)
    one(26, 26, 255, 1, 400000, want=0)
    end(at)

    at = begin("interval_refused", "-5 under 0 or over 2^32 - 1.")
    for iv in (-1, -333333, 2 ** 32, 2 ** 32 + 1, 2 ** 40, MINI, MAXI):
        one(26, 26, 1, 1, iv, want=-5)
        one(34, 34, 255, 255, iv, want=-5)
    end(at)

    at = begin("order_of_the_refusals", "Two or more at once: the first in the request's order.")
    one(10, 25, 0, 0, -1, want=-1)
    one(10, 35, 1, 1, 1, want=-1)
    one(0, 0, 0, 0, 0, want=-1)
    one(28, 30, 0, 0, -1, want=-2)
    one(25, 26, 0, 1, 1, want=-2)
    one(25, 26, 1, 0, 1, want=-2)
    one(25, 26, 1, 1, -1, want=-2)
    one(26, 26, 0, 0, -1, want=-3)
    one(26, 26, 256, 0, 1, want=-3)
    one(26, 26, 0, 1, 2 ** 32, want=-3)
    one(26, 26, 256, 256, 2 ** 32, want=-3)
    one(26, 26, 1, 0, -1, want=-4)
    one(26, 26, 1, 256, 2 ** 32, want=-4)
    end(at)
    return f


# ====================================================================================
# Step 10
# ====================================================================================

def gen10():
    f = File("uvc_probe", "10", ["uvc_probe"], [])
    open_ = []

    def one(done, for_step, ok, want=None):
        r = next_step(done, for_step, ok)
        if want is not None:
            assert r == want
        return "uvc_probe.next_step(%s, %s, %s) == %s" % (num(done), num(for_step), num(ok), num(r))

    f.fn("the_order", "GET_INFO, PROBE set, PROBE get, COMMIT set, the stop.")
    f.check([one(-1, 0, 1, want=1), one(0, 1, 1, want=2), one(1, 2, 1, want=3), one(2, 3, 1, want=4)], per=1)

    f.fn("a_refused_step_stops", "ok 0: the stop, 4, whichever step it was.")
    f.check([one(-1, 0, 0, want=4), one(0, 1, 0, want=4), one(1, 2, 0, want=4), one(2, 3, 0, want=4), one(3, 4, 0, want=4)], per=1)

    f.fn("done_out_of_range", "-1: under -1 or over 3, before the other two are judged.")
    for done in (-2, 4, -3, 5, 100, MINI, MAXI, MAXI - 1, MINI + 1):
        terms = []
        for for_step in sorted({0, 1, 3, 4, -1, min(done + 1, MAXI) if done != MAXI else 0}):
            for ok in (1, 0, 2, -1):
                terms.append(one(done, for_step, ok, want=-1))
        f.check(terms, per=4)

    f.fn("answer_for_another_step", "-2: for_step is not done + 1, before ok is judged.")
    for done in (-1, 0, 1, 2, 3):
        terms = []
        for for_step in (-2, -1, 0, 1, 2, 3, 4, 5, 6, MINI, MAXI):
            if for_step == done + 1:
                continue
            for ok in (1, 0, 2, -1):
                terms.append(one(done, for_step, ok, want=-2))
        f.check(terms, per=4)

    f.fn("ok_neither_0_nor_1", "-3.")
    for done in (-1, 0, 1, 2, 3):
        f.check([one(done, done + 1, ok, want=-3) for ok in (2, -1, 3, 10, 256, MINI, MAXI)], per=7)

    f.fn("the_whole_grid", "Every triple of numbers around the ranges, but the one the request does not answer (done 3, step 4, ok 1).")
    for done in range(-3, 6):
        terms = []
        for for_step in range(-3, 7):
            for ok in range(-2, 4):
                try:
                    terms.append(one(done, for_step, ok))
                except Unclear as e:
                    open_.append((done, for_step, ok))
        f.check(terms, per=6)
    assert open_ == [(3, 4, 1)]
    return f


# ====================================================================================
# Step 11
# ====================================================================================

def gen11():
    f = File("uvc_frame", "11", ["uvc_frame"], ["fill", "kept"], """fn head[&p, &m](p: &p [byte], n: int, m: &!m [int]) -> [] int {
    fill(m);
    return uvc_frame.header(p, n, m);
}

// writes byte 0 and byte 1 of a payload, and reads its header
fn two[&p, &m](p: &!p [byte], length: int, flags: int, n: int, m: &!m [int]) -> [] int {
    p[0] = byte_of(length);
    p[1] = byte_of(flags);
    return head(p, n, m);
}
""")

    def call2(pvar, plen, length, flags, n, mvar="m", mlen=3, want=None):
        p = [0x5A] * plen
        p[0], p[1] = length, flags
        m = [sent(i) for i in range(mlen)]
        r = header(p, n, m)
        if want is not None:
            assert r == want, ((plen, length, flags, n, mlen), r, want)
        return " && ".join(["two(%s, %d, %d, %s, %s) == %s" % (pvar, length, flags, num(n), mvar, num(r))] + m_terms(m, mvar))

    def raw(data, n, mlen=3, want=None, note=None):
        m = [sent(i) for i in range(mlen)]
        r = header(list(data), n, m)
        if want is not None:
            assert r == want, (data, n, mlen, r, want)
        if note:
            f.add("// " + note)
        f.add("region r {")
        f.add("    let p = alloc_slice[r](%d, byte_of(0));" % len(data))
        f.add(*["    p[%d] = byte_of(%d);" % (i, v) for i, v in enumerate(data) if v])
        f.add("    let m = alloc_slice[r](%d, 0);" % mlen)
        f.add("    test.assert(%s);" % " && ".join(["head(p, %s, m) == %s" % (num(n), num(r))] + m_terms(m)))
        f.add("}")

    f.fn("the_three_bits", "FID, EOF, ERR from bits 0, 1 and 6; the answer is byte 0.")
    raw([2, 3], 2, want=2)
    raw([2, 0x40], 2, want=2)
    raw([2, 0], 2, want=2)
    raw([2, 1], 2, want=2)
    raw([2, 2], 2, want=2)
    raw([2, 0x43], 2, want=2)
    raw([2, 0x80], 2, want=2, note="EOH, the reserved bit and the still bit are not judged")
    raw([2, 0xB0], 2, want=2)
    raw([2, 0xF3], 2, want=2)
    raw([2, 0x81, 9, 9, 9], 5, want=2, note="data after the header")
    raw([12, 0x04] + [7] * 10, 12, want=12)
    raw([12, 0x0C] + [7] * 10, 12, want=12)
    raw([12, 0x8F] + [7] * 30, 32, want=12)
    raw([12, 0x8D] + [7] * 30, 32, mlen=6, want=12, note="m is longer: the numbers after the third are left")

    f.fn("every_flags_byte", "All 256, with a header long enough for anything (12) and with the shortest (2).")
    f.add("region r {", "    let p = alloc_slice[r](12, byte_of(90));", "    let q = alloc_slice[r](2, byte_of(90));", "    let m = alloc_slice[r](3, 0);")
    for flags in range(256):
        f.add("    test.assert(%s);" % call2("p", 12, 12, flags, 12))
        f.add("    test.assert(%s);" % call2("q", 2, 2, flags, 2))
    f.add("}")

    f.fn("header_too_short_for_its_flags", "-3: a time needs 6, a clock 8, both 12. Each length from 2 to 13.")
    f.add("region r {", "    let p = alloc_slice[r](16, byte_of(90));", "    let m = alloc_slice[r](3, 0);")
    for flags in (0x04, 0x08, 0x0C, 0x00, 0x87, 0xCB, 0x4F, 0xF3):
        for length in range(2, 14):
            f.add("    test.assert(%s);" % call2("p", 16, length, flags, 16))
    f.add("}")
    m = [0, 0, 0]
    assert header([6, 0x0C, 0, 0, 0, 0], 6, m) == -3 and header([5, 4, 0, 0, 0], 5, m) == -3 and header([6, 4, 0, 0, 0, 0], 6, m) == 6
    assert header([7, 8] + [0] * 5, 7, m) == -3 and header([8, 8] + [0] * 6, 8, m) == 8 and header([11, 12] + [0] * 9, 11, m) == -3

    f.fn("length_refused", "-2: no byte at all, byte 0 under 2, byte 0 over n.")
    raw([], 0, want=-2)
    raw([2, 3], 0, want=-2, note="n is 0 over a slice that holds a header")
    raw([0], 1, want=-2)
    raw([1], 1, want=-2)
    raw([2], 1, want=-2, note="one byte: byte 0 says two")
    raw([255], 1, want=-2)
    raw([0, 0], 2, want=-2)
    raw([1, 0], 2, want=-2)
    raw([1, 3, 0, 0], 4, want=-2)
    raw([3, 0], 2, want=-2)
    raw([3, 0, 0], 3, want=3)
    raw([2, 3, 0, 0], 1, want=-2, note="n is 1 over a longer slice")
    raw([12, 0x0C] + [0] * 18, 11, want=-2, note="byte 0 is within the slice and over n")
    raw([12, 0x0C] + [0] * 18, 12, want=12)
    raw([255, 0] + [1] * 253, 255, want=255, note="a header that is the whole payload, 255 bytes")
    raw([255, 0x0F] + [1] * 253, 254, want=-2)
    raw([255, 0x0F] + [1] * 298, 300, want=255)

    f.fn("n_not_within_p", "-1.")
    raw([2, 3], 3, want=-1)
    raw([2, 3], -1, want=-1)
    raw([2, 3], MAXI, want=-1)
    raw([2, 3], MINI, want=-1)
    raw([], 1, want=-1)
    raw([], -1, want=-1)
    raw([12, 0x0C] + [0] * 10, 13, want=-1)

    f.fn("m_too_short", "-4, the last refusal: a header that is good, and an m under three numbers.")
    for mlen in (0, 1, 2):
        raw([2, 3], 2, mlen=mlen, want=-4)
        raw([12, 0x4F] + [0] * 10, 12, mlen=mlen, want=-4)
    raw([2, 3], 2, mlen=3, want=2)
    raw([2, 3], 2, mlen=4, want=2)

    f.fn("order_of_the_refusals", "Two or more at once: the first in the request's order.")
    for mlen in (0, 2, 3):
        raw([2, 3], 3, mlen=mlen, want=-1)
        raw([1, 0x0C], 3, mlen=mlen, want=-1, note="n not within p, byte 0 under 2, flags, m")
        raw([1, 0x0C], 2, mlen=mlen, want=-2, note="byte 0 under 2 and flags it is too short for: the length is first")
        raw([13, 0x0C] + [0] * 10, 12, mlen=mlen, want=-2)
        raw([6, 0x0C, 0, 0, 0, 0], 5, mlen=mlen, want=-2)
        raw([], 0, mlen=mlen, want=-2)
        raw([6, 0x0C, 0, 0, 0, 0], 6, mlen=mlen, want=-3, note="flags before m")
        raw([2, 0x04], 2, mlen=mlen, want=-3)
        raw([7, 0x08, 0, 0, 0, 0, 0], 7, mlen=mlen, want=-3)
    return f


# ====================================================================================

def write(f, folder):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f.name())
    text = f.text()
    assert "\r" not in text
    with open(path, "w") as out:
        out.write(text)
    p = subprocess.run([CANCHO, "fmt", path], env=ENV, capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stdout + p.stderr)
        sys.exit("fmt refused " + path)
    size = os.path.getsize(path)
    assert size < 1024 * 1024, path
    return path, size


def run(path, src=REF):
    files = sorted(os.path.join(src, x) for x in os.listdir(src) if x.endswith(".cho"))
    p = subprocess.run([CANCHO, "test", "--std", path] + files, env=ENV, capture_output=True, text=True, cwd=HERE)
    tail = (p.stdout + p.stderr).strip().split("\n")
    return p.returncode, tail


def main():
    f03, recs = gen03(False)
    f02, seen02 = gen02()
    files = [gen01(), f02, f03, gen04(recs), gen05(), gen08(), gen10(), gen11()]
    bad = 0
    for f in files:
        path, size = write(f, PROOFS)
        code, tail = run(path)
        print("step %s  %-28s %2d test functions, %4d assertions, %6d bytes: %s"
              % (f.step, f.name(), len(f.fns), f.asserts(), size, tail[-1]))
        if code != 0:
            bad += 1
            print("\n".join(tail[-30:]))
    print("step 02: %d calls where the request leaves the answer open (any listed outcome accepted)" % seen02["unclear"])
    # Not a held-out test: step 03 with a frame as seven numbers and its intervals, for when the request is settled.
    strict, _ = gen03(True)
    path, size = write(strict, PENDING)
    os.replace(path, os.path.join(PENDING, "uvc_desc_proof03_seven_numbers_test.cho"))
    code, tail = run(os.path.join(PENDING, "uvc_desc_proof03_seven_numbers_test.cho"))
    print("pending (not a proof): step 03 with seven numbers a frame, %d assertions: %s" % (strict.asserts(), tail[-1]))
    sys.exit(1 if bad or code else 0)


if __name__ == "__main__":
    main()
