"""Read-only native Bio-Formats smoke test against a pinned public CZI fixture."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SOURCE = {
    "fixture": (
        "https://raw.githubusercontent.com/AllenCellModeling/aicspylibczi/418b4ff0a83c615e11acb80179906fd6b73493e3/aicspylibczi/tests/resources/Multiscene_CZI_3Scenes.czi",
        "92869e25e363e8dd426113a46e85c9b9760f8e53ca8c0d06a7421f3f42fb421f",
        "Multiscene_CZI_3Scenes.czi"),
    "bf8": ("https://github.com/ome/bioformats/releases/download/v8.5.0/bioformats_package.jar",
            "c6e60665d53a334b66e4d635340151f403dfe57a64704c573dd4c03b873befb9", "bf8.jar"),
    "bf9": ("https://repo.maven.apache.org/maven2/org/openmicroscopy/bioformats_package/9.0.0/bioformats_package-9.0.0.jar",
            "330db98c88671e65e11bfd01ce1743a8e47fb1ebf49e3227d77515a71a1b790d", "bf9.jar"),
}
GROUPS = (("Image:0", "Image:1"), ("Image:2", "Image:3"))
EXPECTED_EXTENTS = ((48.7, 48.6), (140.8, 117.7))

def get_file(key, provided, directory):
    url, digest, name = SOURCE[key]
    path = Path(provided).resolve() if provided else directory / name
    if not provided:
        subprocess.run(["curl", "--fail", "--location", "--retry", "3",
                        "--connect-timeout", "20", "--max-time", "180",
                        "-o", str(path), url], check=True)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise RuntimeError(f"{key} SHA-256 mismatch")
    return path

def run_java(jar, sample, *args):
    proc = subprocess.run(["java", "-Dfile.encoding=UTF-8", "-cp", str(jar),
                           "loci.formats.tools.ImageInfo", "-nopix", "-no-upgrade",
                           *args, str(sample)], capture_output=True, check=True, timeout=180)
    return proc.stdout.decode("utf-8")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checker", type=Path, default=Path("pyramid_fov_check.py"))
    for name in SOURCE: parser.add_argument("--"+name, type=Path)
    args=parser.parse_args()
    checker=args.checker.resolve()
    if not checker.is_file(): parser.error("checker does not exist")
    report={}
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d)
        sample=get_file("fixture",args.fixture,folder)
        for key, version, expected in (("bf8","8.5.0",1),("bf9","9.0.0",0)):
            jar=get_file(key,getattr(args,key),folder)
            grouping=run_java(jar,sample,"-noflat")
            series=re.search(r"Series count\s*=\s*(\d+)",grouping)
            resolutions=re.findall(r"Resolutions\s*=\s*(\d+)",grouping)
            if not series or series.group(1)!="3" or resolutions!=["2","2"]:
                raise RuntimeError(f"{version}: unexpected nonflattened grouping")
            raw=run_java(jar,sample,"-omexml-only")
            start=raw.index("<?xml"); end=raw.index("</OME>",start)+len("</OME>")
            xml=folder/(key+".xml")
            xml.write_bytes((raw[start:end]+"\n").encode("utf-8"))
            results=[]
            for i,ids in enumerate(GROUPS):
                p=subprocess.run([sys.executable,str(checker),str(xml),"--levels",*ids],
                                 capture_output=True,text=True,timeout=30)
                if p.returncode != expected:
                    raise RuntimeError(f"{version} {ids}: expected {expected}, got {p.returncode}: {p.stderr}")
                record=json.loads(p.stdout)
                if record["consistent"] != (expected==0):
                    raise RuntimeError("inconsistent exit and JSON")
                levels=record["levels"]
                for axis,value in enumerate(EXPECTED_EXTENTS[i]):
                    if not math.isclose(levels[0]["extent_um"][axis],value,rel_tol=1e-9):
                        raise RuntimeError("baseline extent changed")
                    ratio=levels[1]["extent_um"][axis]/value
                    if expected==0 and not math.isclose(ratio,1,rel_tol=1e-9):
                        raise RuntimeError("fixed-version extent changed")
                    if expected==1 and not .49<=ratio<=.51:
                        raise RuntimeError("old-version failure mode changed")
                results.append({"group":ids,"exit":p.returncode,"audit":record})
            report[version]={"series_count":3,"pyramid_resolutions":[2,2],"results":results}
    print(json.dumps(report,indent=2))

if __name__ == "__main__":
    main()
