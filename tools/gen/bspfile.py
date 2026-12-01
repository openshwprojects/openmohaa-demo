"""Minimal reader/writer for MoHAA BSP files (ident "2015", version 19).
Layout from code/qcommon/qfiles.h."""
import struct

BSP_IDENT = b"2015"
HEADER_LUMPS = 28
LUMP_NAMES = [
    "shaders", "planes", "lightmaps", "surfaces", "drawverts", "drawindexes", "leafbrushes",
    "leafsurfaces", "leafs", "nodes", "sideequations", "brushsides", "brushes", "models", "entities",
    "visibility", "lightgridpalette", "lightgridoffsets", "lightgriddata", "spherelights",
    "spherelightvis", "lightdefs", "terrain", "terrainindexes", "staticmodeldata", "staticmodeldef",
    "staticmodelindexes", "dummy10",
]
LUMP = {n: i for i, n in enumerate(LUMP_NAMES)}


class Bsp:
    def __init__(self, path):
        data = open(path, "rb").read()
        ident, self.version, self.checksum = struct.unpack_from("<4sii", data, 0)
        assert ident == BSP_IDENT, ident
        self.lumps = []
        for i in range(HEADER_LUMPS):
            ofs, ln = struct.unpack_from("<ii", data, 12 + i * 8)
            self.lumps.append(data[ofs:ofs + ln])

    def models(self):
        raw = self.lumps[LUMP["models"]]
        out = []
        for i in range(len(raw) // 40):
            v = struct.unpack_from("<6f4i", raw, i * 40)
            out.append((v[0:3], v[3:6]))
        return out

    def save(self, path):
        header_size = 12 + HEADER_LUMPS * 8
        body = b""
        table = []
        for blob in self.lumps:
            table.append((header_size + len(body), len(blob)))
            body += blob + b"\0" * ((4 - len(blob) % 4) % 4)
        hdr = struct.pack("<4sii", BSP_IDENT, self.version, self.checksum)
        hdr += b"".join(struct.pack("<ii", o, l) for o, l in table)
        with open(path, "wb") as f:
            f.write(hdr + body)


if __name__ == "__main__":
    import sys
    b = Bsp(sys.argv[1])
    print("version", b.version)
    for n, blob in zip(LUMP_NAMES, b.lumps):
        if blob:
            print(f"  {n:20s} {len(blob):9d} bytes")
    print("world bounds", b.models()[0])
    lm = len(b.lumps[LUMP["lightmaps"]])
    print("lightmap pages (128x128 RGB):", lm // (128 * 128 * 3))
