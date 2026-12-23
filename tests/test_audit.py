import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from pyramid_fov_check import audit, NS

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "fixtures"
IDS = ["Image:0", "Image:1", "Image:2"]

class AuditTests(unittest.TestCase):
    def test_real_old_runtime(self):
        r = audit(FIX/"bioformats-8.5.0.xml", IDS, 1)
        self.assertFalse(r["consistent"])
        self.assertEqual([l["extent_um"] for l in r["levels"]],
                         [[256,256],[128,128],[64,64]])
    def test_real_new_runtime(self):
        r = audit(FIX/"bioformats-9.0.0.xml", IDS, 1)
        self.assertTrue(r["consistent"])
        self.assertEqual([l["extent_um"] for l in r["levels"]], [[256,256]]*3)
    def test_cli(self):
        for v, rc in [("8.5.0", 1), ("9.0.0", 0)]:
            p = subprocess.run([sys.executable, str(ROOT/"pyramid_fov_check.py"),
                                str(FIX/f"bioformats-{v}.xml"), "--levels", *IDS],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, rc, p.stderr)
            self.assertEqual(json.loads(p.stdout)["consistent"], rc == 0)
    def test_mapping_required(self):
        for ids in [IDS[:1], ["Image:0","Image:0"], IDS[::-1], ["Image:0","Image:4"]]:
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                audit(FIX/"bioformats-9.0.0.xml", ids, 1)
    def test_bad_tolerance(self):
        for t in [float("nan"), float("inf"), -1, 100]:
            with self.subTest(t=t), self.assertRaises(ValueError):
                audit(FIX/"bioformats-9.0.0.xml", IDS, t)
    def modify(self, attribute, value, index=1):
        with tempfile.TemporaryDirectory() as d:
            root=ET.parse(FIX/"bioformats-9.0.0.xml")
            p=root.findall(NS+"Image")[index].find(NS+"Pixels")
            if value is None: del p.attrib[attribute]
            else: p.set(attribute,value)
            path=Path(d)/"x.xml"
            root.write(path, encoding="utf-8", xml_declaration=True)
            return audit(path, IDS, 1)
    def test_units(self):
        self.assertTrue(self.modify("PhysicalSizeXUnit", "µm")["consistent"])
        self.assertFalse(self.modify("PhysicalSizeXUnit", "nm")["consistent"])
        self.assertFalse(self.modify("PhysicalSizeXUnit", "mm")["consistent"])
        self.assertTrue(self.modify("PhysicalSizeXUnit", None)["consistent"])
    def test_equivalent_mixed_units(self):
        with tempfile.TemporaryDirectory() as d:
            tree = ET.parse(FIX/"bioformats-9.0.0.xml")
            p = tree.findall(NS+"Image")[1].find(NS+"Pixels")
            p.set("PhysicalSizeX", "500")
            p.set("PhysicalSizeXUnit", "nm")
            p.set("PhysicalSizeY", "0.001")
            p.set("PhysicalSizeYUnit", "mm")
            path = Path(d)/"mixed.xml"
            tree.write(path, encoding="utf-8", xml_declaration=True)
            self.assertTrue(audit(path, IDS, 1)["consistent"])
    def test_bad_metadata(self):
        for attr, val in [("PhysicalSizeX", None), ("PhysicalSizeX","0"),
                          ("PhysicalSizeY","nan"), ("PhysicalSizeY","inf"),
                          ("PhysicalSizeXUnit","pixel"), ("SizeX","0"),
                          ("SizeY","5.0"), ("SizeX","1025"),
                          ("SizeC","2"), ("Type","uint16"), ("Type","bogus")]:
            with self.subTest(attr=attr,val=val), self.assertRaises(ValueError):
                self.modify(attr,val)
    def test_axis_specific_diff(self):
        r=self.modify("PhysicalSizeX","0.4")
        self.assertFalse(r["consistent"])
        self.assertAlmostEqual(r["levels"][1]["relative_delta_percent_xy"][0], -20)
        self.assertEqual(r["levels"][1]["relative_delta_percent_xy"][1], 0)
    def test_dtd(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"d.xml"
            p.write_bytes(b'<!DOCTYPE OME [<!ENTITY xx "x">]><OME/>')
            with self.assertRaises(ValueError):
                audit(p, IDS, 1)
    def test_wrong_namespace(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.xml"; p.write_text("<OME/>")
            with self.assertRaises(ValueError): audit(p, IDS, 1)
    def test_invalid_cli_exit(self):
        p=subprocess.run([sys.executable,str(ROOT/"pyramid_fov_check.py"),
                          str(FIX/"bioformats-9.0.0.xml"),"--levels","Image:0","Image:99"],
                         capture_output=True,text=True)
        self.assertEqual(p.returncode,2)

if __name__ == "__main__":
    unittest.main()
