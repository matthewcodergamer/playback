"""Read MP4 edit lists (elst). Stream-copied cuts from AV1/YouTube downloads keep the preceding keyframe
GOP as hidden pre-roll; browsers honour the edit list, but ffmpeg's decode path here emits every frame.
We read the edit list ourselves and trim to exactly the presented window, so the processed clip shows
the same frames the source file presents."""
import struct


def _boxes(buf, off, end):
    while off + 8 <= end:
        size, typ = struct.unpack(">I4s", buf[off:off + 8]); hdr = 8
        if size == 1:
            size = struct.unpack(">Q", buf[off + 8:off + 16])[0]; hdr = 16
        elif size == 0:
            size = end - off
        yield typ.decode("latin1"), off + hdr, off + size
        off += size


def presented_window(path):
    """Return (start_seconds_in_decode_timeline, duration_seconds) for the first video track, or None."""
    buf = open(path, "rb").read()
    moov = next(((s, e) for t, s, e in _boxes(buf, 0, len(buf)) if t == "moov"), None)
    if not moov: return None
    mvhd_ts = None
    for t, s, e in _boxes(buf, *moov):
        if t == "mvhd":
            v = buf[s]; mvhd_ts = struct.unpack(">I", buf[s + (20 if v == 1 else 12): s + (24 if v == 1 else 16)])[0]
        if t != "trak": continue
        elst, mdhd_ts, is_video = None, None, False
        for t2, s2, e2 in _boxes(buf, s, e):
            if t2 == "edts":
                for t3, s3, e3 in _boxes(buf, s2, e2):
                    if t3 == "elst":
                        v = buf[s3]; n = struct.unpack(">I", buf[s3 + 4:s3 + 8])[0]; p = s3 + 8; ents = []
                        for _ in range(n):
                            if v == 1:
                                d, m = struct.unpack(">Qq", buf[p:p + 16]); p += 16
                            else:
                                d, m = struct.unpack(">Ii", buf[p:p + 8]); p += 8
                            p += 4; ents.append((d, m))
                        elst = ents
            if t2 == "mdia":
                for t3, s3, e3 in _boxes(buf, s2, e2):
                    if t3 == "mdhd":
                        v = buf[s3]; mdhd_ts = struct.unpack(">I", buf[s3 + (20 if v == 1 else 12): s3 + (24 if v == 1 else 16)])[0]
                    if t3 == "hdlr" and buf[s3 + 8:s3 + 12] == b"vide": is_video = True
        if is_video and elst and mdhd_ts and mvhd_ts:
            ents = [x for x in elst if x[1] != -1]
            if not ents: return None
            d, m = ents[0]
            return m / mdhd_ts, sum(x[0] for x in ents) / mvhd_ts
    return None
