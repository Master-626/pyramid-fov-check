"""Regenerate OME-XML using a locally provided, version-pinned Bio-Formats JAR."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

PINS = {
    "8.5.0": "c6e60665d53a334b66e4d635340151f403dfe57a64704c573dd4c03b873befb9",
    "9.0.0": "330db98c88671e65e11bfd01ce1743a8e47fb1ebf49e3227d77515a71a1b790d",
}
NAME = "pyramid&sizeX=1024&sizeY=512&resolutions=3&resolutionScale=2&physicalSizeX=0.25&physicalSizeY=0.5.fake"

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("version", choices=PINS)
    ap.add_argument("jar", type=Path)
    ap.add_argument("output", type=Path)
    a=ap.parse_args()
    jar=a.jar.resolve()
    if hashlib.sha256(jar.read_bytes()).hexdigest() != PINS[a.version]:
        ap.error("JAR SHA-256 differs from the recorded distribution")
    with tempfile.TemporaryDirectory() as d:
        fake=Path(d)/NAME; fake.touch()
        p=subprocess.run(["java","-Dfile.encoding=UTF-8","-cp",str(jar),"loci.formats.tools.ImageInfo",
                          "-nopix","-omexml-only","-no-upgrade",fake.name],
                         cwd=d,check=True,capture_output=True)
        out=p.stdout.decode("utf-8")
        start=out.index("<?xml")
        end=out.index("</OME>",start)+len("</OME>")
        xml=out[start:end]
        ET.fromstring(xml)
        # Refuse accidental overwrite of the original evidence.
        with a.output.open("x",encoding="utf-8",newline="\n") as f:
            f.write(xml+"\n")

if __name__=="__main__":
    main()
