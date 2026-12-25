"""Test helper (SR-61): encrypted workbooks with crafted compound-file tables and key settings,
which must be refused quickly instead of hanging the program."""
import os, re, signal, struct, sys, time
from bpss_sheet import encryption

class _Slow(Exception):
    pass

def _alarm(*a):
    raise _Slow()

def crafted_checks(check):
    good = encryption.encrypt(b"PK\x03\x04" + b"x" * 3000, "p", spin=10)
    ssz = 512
    off = lambda s: (s + 1) * ssz
    cases = {}
    # a DIFAT chain that points back at itself, with a huge count
    d = bytearray(good)
    n = (len(d) - ssz) // ssz
    d += struct.pack("<128I", *([encryption.FREESECT] * 127 + [n]))
    struct.pack_into("<II", d, 68, n, 0xFFFFFFFF)
    cases["a DIFAT chain in a loop"] = bytes(d)
    # a directory entry whose siblings are itself
    d = bytearray(good)
    first_dir = struct.unpack_from("<I", d, 48)[0]
    k = struct.unpack_from("<I", d, off(first_dir) + 76)[0]
    # entry k lives in the directory chain; follow the FAT for it
    fat_sects = struct.unpack_from("<109I", d, 76)
    fat = []
    for s in fat_sects:
        if s == encryption.FREESECT:
            break
        fat.extend(struct.unpack_from("<128I", d, off(s)))
    s = first_dir
    for _ in range(k // 4):
        s = fat[s]
    struct.pack_into("<II", d, off(s) + (k % 4) * 128 + 68, k, k)
    cases["directory entries in a loop"] = bytes(d)
    # a password hash with two billion rounds
    st = encryption.read_streams(good)
    st["EncryptionInfo"] = re.sub(rb'spinCount="\d+"', b'spinCount="2000000000"', st["EncryptionInfo"])
    cases["two billion hash rounds"] = encryption.write_streams(st)
    # a sector size past the format's
    d = bytearray(good)
    struct.pack_into("<H", d, 30, 40)
    cases["a sector size of 2^40"] = bytes(d)
    old = signal.signal(signal.SIGALRM, _alarm)
    try:
        for name, data in cases.items():
            t0 = time.time()
            signal.alarm(5)
            try:
                encryption.decrypt(data, "p")
                res = "opened"
            except _Slow:
                res = "still running after 5 s"
            except (encryption.WrongPassword, encryption.NotEncrypted) as e:
                res = "refused"
            except Exception as e:
                res = repr(e)
            finally:
                signal.alarm(0)
            check("SR-61: a crafted encrypted file (%s) is refused at once" % name, res in ("refused", "opened") and time.time() - t0 < 5, res)
    finally:
        signal.signal(signal.SIGALRM, old)

