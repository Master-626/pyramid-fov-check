# Pyramid FOV Check

[![tests](https://github.com/Master-626/pyramid-fov-check/actions/workflows/test.yml/badge.svg)](https://github.com/Master-626/pyramid-fov-check/actions/workflows/test.yml)
[![tests and native CZI reproduction](https://github.com/Master-626/pyramid-fov-check/actions/workflows/native-czi.yml/badge.svg)](https://github.com/Master-626/pyramid-fov-check/actions/workflows/native-czi.yml)

A small offline, read-only check for **explicitly mapped, full-field pyramid levels** in a Bio-Formats flattened OME-XML export. It compares X and Y physical extents separately: pixel count × calibrated pixel size. It does not load images or guess which series belong together.

This is an **independent checking tool**. It does not modify Bio-Formats, and it is not an upstream fix: the pyramid pixel-size scaling change discussed below was made by the Bio-Formats project itself.

## Why this matters

Bio-Formats [9.0.0, released December 15, 2026](https://www.openmicroscopy.org/2026/12/15/bio-formats-9-0-0.html), addresses physical pixel size scaling for several pyramid readers. The upstream [PR #4479](https://github.com/ome/bioformats/pull/4479) documents the change. On the same **synthetic Bio-Formats FakeReader file** with known anisotropic calibration, we actually ran official JARs:

| Version | Full 1024×512 | Level 512×256 | Level 256×128 | Check |
|---|---|---|---|---|
| 8.5.0 | 256×256 µm | 128×128 µm | 64×64 µm | inconsistent |
| 9.0.0 | 256×256 µm | 256×256 µm | 256×256 µm | consistent |

The old reader repeats the full-resolution pitch, causing a 50% linear extent reduction at the first subresolution and 75% at the second. The new reader scales both axes. This first reproduction uses a simulated input. The same checker was then run, unchanged, on real public slides (next section). None of this is a fix to the upstream library, and none of it proves that every file has this bug.

## Real-slide evidence

Both failure modes were reproduced on real, publicly available slides with the unchanged checker:

| Real slide | Pyramid levels checked | Bio-Formats 8.5.0 | Bio-Formats 9.0.0 | What 8.5.0 got wrong |
|---|---|---|---|---|
| Aperio SVS [`239551`](evidence/real-svs/README.md) (WSILabs, CC BY 4.0) | Image:0, Image:1, Image:2 | **exit 2** (invalid / missing calibration) | **exit 0** (consistent) | lower levels have no `PhysicalSizeX/Y` at all |
| Zeiss CZI [`Multiscene_CZI_3Scenes.czi`](evidence/real-czi/README.md) (AllenCellModeling test resource) | Image:0 + Image:1, and Image:2 + Image:3 | **exit 1** on both groups (≈50% extent loss) | **exit 0** on both groups | lower levels keep the full-resolution pixel size |

On the SVS, 9.0.0 reports an X extent of 11920.3033 µm at all three levels; the Y extent differs by −0.0249% and −0.0582%, well within the 1% tolerance. On the CZI, the two pyramid groups are audited separately and the standalone series Image:4 is excluded. Associated images (thumbnail, label, overview) are never pyramid levels. In the recorded SVS run, an incorrect group that included the associated image Image:3 returned exit 2.

The included `*-projection.xml` files keep only selected Image/Pixels attributes and are reduced snippets, not the original exports; they replay to the same exit codes as the recorded full exports. Exit codes: 0 consistent, 1 outside tolerance, 2 unsupported or invalid input (including missing calibration). Missing data is never a pass.

Reproduce these checks directly:

```sh
python pyramid_fov_check.py evidence/real-svs/svs-8.5.0-projection.xml --levels Image:0 Image:1 Image:2   # exit 2
python pyramid_fov_check.py evidence/real-svs/svs-9.0.0-projection.xml --levels Image:0 Image:1 Image:2   # exit 0
python pyramid_fov_check.py evidence/real-czi/czi-8.5.0-projection.xml --levels Image:0 Image:1           # exit 1
python pyramid_fov_check.py evidence/real-czi/czi-9.0.0-projection.xml --levels Image:0 Image:1           # exit 0
```

Provenance, licenses and SHA-256 manifests: [evidence/real-svs/](evidence/real-svs/README.md) and [evidence/real-czi/](evidence/real-czi/README.md). The slides themselves are not redistributed.

## Run

Python 3.10+; no third-party Python dependencies.

```sh
python pyramid_fov_check.py fixtures/bioformats-8.5.0.xml --levels Image:0 Image:1 Image:2
python pyramid_fov_check.py fixtures/bioformats-9.0.0.xml --levels Image:0 Image:1 Image:2
```

Choose IDs from the flattened export with **the full-resolution image first and each smaller level in order**, all known to represent the same field. Never include thumbnail, macro, label, crop, or independent scenes. For a file with multiple pyramids, separately check each group. No automatic grouping. Export with Bio-Formats `showinf -nopix -omexml-only -no-upgrade INPUT` (default flattened resolutions); save only the XML document, not debug logs.

JSON includes input SHA-256, image IDs, dimensions, per-axis pixel sizes, extents in µm, percent deviation from the first level, and the Boolean result. Default tolerance ±1% per axis, adjustable using `--tolerance-percent` based on your documented rounding/edge convention. Exit 0 consistent; 1 outside tolerance; 2 unsupported or invalid input. Missing data is not a pass.

## Reproduction

See [fixtures/REPRODUCTION.md](fixtures/REPRODUCTION.md). Only generated XML, reduced real-slide projections and reproduction instructions are included, not Java binaries or real microscopy image data.

## Continuous integration

- [`.github/workflows/test.yml`](.github/workflows/test.yml): the 12 unit/CLI tests on Ubuntu and Windows × Python 3.10, 3.12 and 3.13.
- [`.github/workflows/native-czi.yml`](.github/workflows/native-czi.yml): the same unit-test matrix plus **native CZI jobs on Ubuntu and Windows**. Those jobs install Java 21, download the checksum-pinned public CZI and both official Bio-Formats package JARs, export the slide with each JAR and run [`ci/verify_czi.py`](ci/verify_czi.py), which requires exit 1 (8.5.0) and exit 0 (9.0.0) for both pyramid groups.

Locally, with Java 21 and network access (or with already downloaded files via `--fixture`, `--bf8`, `--bf9`):

```sh
python ci/verify_czi.py
```

## Scope

Supports UTF-8 OME 2016-06 XML, physically calibrated X/Y axes in µm, nm, mm, cm, or m (OME's default µm when unit omitted), same Z/C/T dimensions and pixel type. No image format decoding, XML schema validation, biological measurements, geometry, orientation, optical calibration, or correction of metadata. Same field and membership are the caller's assertion. A mismatch could be a legitimate crop/padding convention or an incorrect mapping; investigate, do not automatically correct. A match cannot establish absolute calibration correctness: all levels might share the same scale error. Do not use this as clinical validation.

```sh
python -m unittest discover -s tests -v
```

Local validation: 12 unit/CLI tests passed on Linux with Python 3.10.22, 3.12.16 and 3.13.5. The fixture regeneration was rerun and matched both archived XML documents byte for byte. The real-slide projections replay to exit 2 → 0 (SVS) and exit 1 → 0 (CZI, both groups).

## License

Code is MIT licensed ([LICENSE](LICENSE)). The SVS metadata evidence derives from Whole-slide image '239551', (c) Toby C. Cornish / WSILabs, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see [evidence/real-svs/239551.svs.LICENSE](evidence/real-svs/239551.svs.LICENSE).
