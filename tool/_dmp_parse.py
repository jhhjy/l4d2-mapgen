import struct

p = r"C:\Program Files (x86)\Steam\dumps\crash_left4dead2.exe_20261118215655_1.dmp"
d = open(p, "rb").read()
sig, ver, nstreams, dir_rva = struct.unpack_from("<4sIII", d, 0)
print("size", len(d), "sig", sig, "ver", ver, "streams", nstreams, "dir", dir_rva)

entries = []
for i in range(nstreams):
    off = dir_rva + i * 12
    stype, rva, size = struct.unpack_from("<III", d, off)
    entries.append((stype, rva, size))
    if i < 30:
        print("  stream %2d type=%d rva=%d size=%d" % (i, stype, rva, size))

exc = [e for e in entries if e[0] == 6]
if exc:
    rva, size = exc[0][1], exc[0][2]
    print("exception stream rva", rva, "size", size)
    tid = struct.unpack_from("<I", d, rva)[0]
    code, flags = struct.unpack_from("<II", d, rva + 8)
    rec, addr = struct.unpack_from("<QQ", d, rva + 16)
    nparam = struct.unpack_from("<I", d, rva + 32)[0]
    print("tid=%#x code=%#010x flags=%#x rec=%#x addr=%#x nparam=%d" % (tid, code, flags, rec, addr, nparam))
    if 0 < nparam <= 15:
        params = struct.unpack_from("<15Q", d, rva + 40)[:nparam]
        print("params:", [hex(x) for x in params])
