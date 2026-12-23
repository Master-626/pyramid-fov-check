"""Compare physical XY field extents of explicitly mapped OME-XML images."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

NS = "{http://www.openmicroscopy.org/Schemas/OME/2016-06}"
UM = {"µm": 1., "nm": .001, "mm": 1000., "cm": 10000., "m": 1e6}
PIXEL_TYPES = {"int8","int16","int32","uint8","uint16","uint32","float","double","complex","double-complex","bit"}
MAX_BYTES = 16 * 1024 * 1024

def positive_int(value):
    if not value or not re.fullmatch(r"[0-9]{1,10}", value) or int(value) <= 0:
        raise ValueError(f"invalid dimension: {value!r}")
    return int(value)

def size_um(p, axis):
    value = p.get("PhysicalSize" + axis)
    unit = p.get("PhysicalSize" + axis + "Unit", "µm")
    if value is None or unit not in UM:
        raise ValueError(f"missing physical size or unsupported {axis} unit: {unit!r}")
    result = float(value) * UM[unit]
    if not math.isfinite(result) or result <= 0:
        raise ValueError(f"invalid physical size {axis}: {value!r}")
    return result

def load(path):
    with open(path, "rb") as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("XML larger than 16 MiB")
    s = data.decode("utf-8-sig")
    if "\x00" in s or re.search(r"<!\s*(DOCTYPE|ENTITY)", s, flags=re.I):
        raise ValueError("DTD, entities or non-UTF-8 XML unsupported")
    root = ET.fromstring(s)
    if root.tag != NS + "OME":
        raise ValueError("expected OME 2016-06 XML")
    images = {}
    for image in root.findall(NS + "Image"):
        ident = image.get("ID")
        if not ident or ident in images:
            raise ValueError("missing or duplicate Image ID")
        images[ident] = image
    return images, hashlib.sha256(data).hexdigest()

def audit(path, ids, tolerance):
    if not math.isfinite(tolerance) or not 0 <= tolerance < 100:
        raise ValueError("tolerance-percent must be finite and in [0,100)")
    if len(ids) < 2 or len(ids) != len(set(ids)):
        raise ValueError("specify at least two distinct Image IDs, full level first")
    images, digest = load(path)
    levels = []
    signature = None
    for ident in ids:
        if ident not in images:
            raise ValueError(f"missing Image ID: {ident}")
        ps = images[ident].findall(NS + "Pixels")
        if len(ps) != 1:
            raise ValueError(f"{ident}: expected exactly one Pixels element")
        p = ps[0]
        sizes = {a: positive_int(p.get("Size"+a)) for a in "XYZCT"}
        sig = (sizes["Z"], sizes["C"], sizes["T"], p.get("Type"))
        if sig[-1] not in PIXEL_TYPES or (signature is not None and sig != signature):
            raise ValueError(f"{ident}: inconsistent Z/C/T or pixel type")
        signature = sig
        xy = [sizes[a] for a in "XY"]
        pitch = [size_um(p, a) for a in "XY"]
        extent = [n*d for n,d in zip(xy,pitch)]
        if not all(math.isfinite(x) and x > 0 for x in extent):
            raise ValueError(f"{ident}: unrepresentable physical extent")
        if levels:
            prior = levels[-1]["size_xy"]
            if any(n > m for n,m in zip(xy,prior)) or xy == prior:
                raise ValueError(f"{ident}: dimensions do not decrease")
        base = levels[0]["extent_um"] if levels else extent
        delta = [(v/b-1)*100 for v,b in zip(extent,base)]
        if not all(math.isfinite(d) for d in delta):
            raise ValueError(f"{ident}: unrepresentable relative extent")
        levels.append({"image_id": ident, "size_xy": xy, "pixel_um": pitch,
                       "extent_um": extent, "relative_delta_percent_xy": delta,
                       "within_tolerance": all(abs(d) <= tolerance for d in delta)})
    return {"input_sha256": digest, "tolerance_percent": tolerance,
            "levels": levels, "consistent": all(l["within_tolerance"] for l in levels)}

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("xml", type=Path)
    ap.add_argument("--levels", nargs="+", required=True, metavar="IMAGE_ID",
                    help="explicit Image IDs in full-to-reduced order")
    ap.add_argument("--tolerance-percent", type=float, default=1.0)
    args = ap.parse_args(argv)
    try:
        result = audit(args.xml, args.levels, args.tolerance_percent)
    except (ValueError, OSError, ET.ParseError, OverflowError) as error:
        print(f"Invalid input: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["consistent"] else 1

if __name__ == "__main__":
    sys.exit(main())
