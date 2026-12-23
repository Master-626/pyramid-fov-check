# Real Aperio SVS follow-through (December 23, 2026)

Independent run on Debian 13 amd64 / Java 21 with the **unchanged** original Pyramid FOV Check archive (SHA-256 f724df58e0d6a958ca7f201f7e4c33ba2559d41a920b2a35b98fc8bdc785a9c5). Both Bio-Formats JAR SHA-256 digests matched the original package's recorded acquisition hashes. No source changes.

## Public fixture

Whole-slide image '239551', (c) Toby C. Cornish / WSILabs, licensed under CC BY 4.0: https://creativecommons.org/licenses/by/4.0/
Source: https://github.com/WSILabs/wsi-fixtures/releases/tag/v8 (svs.tar, member svs/239551.svs).
Fixture SHA-256 019946dbe04eefaee18a90bb3222ae5ac51f081736ff1e195d0a52169ccc9535, verified against distributed provenance. The original slide was unchanged. The original license and provenance files are included. The slide, associated images, raw XML descriptions, acquisition dates and original metadata are not redistributed in this supplement.

## Findings

Actual Bio-Formats flattened export from each release:
| Level | Pixels X×Y | 8.5.0 µm/px | 9.0.0 µm/px |
|---|---:|---:|---:|
| 0 | 23999×8015 | 0.4967 | 0.4967 |
| 1 | 5999×2003 | absent | 1.9870483913985664 |
| 2 | 2999×1001 | absent | 3.974759353117706 |

Both versions' nonflattened metadata runs show series 0 has 3 resolutions. Other two flattened series (Image:3 and Image:4) are associated images, not pyramid levels. The unchanged tool correctly returns **2 invalid/missing calibration** for older XML, and **0 consistent** for 9.0.0. The latter's X extent is 11920.3033 µm at all levels; Y extent differs by -0.0249324% and -0.0581853% at the two lower levels, within the tool's 1% tolerance. The tiny residual is consistent with integer-dimension rounding and scaling both axes by the X ratio, not exact identity. An incorrect group including Image:3 returned exit 2.

An independent read of the classic TIFF headers (not Bio-Formats) found:
- IFD0 23999×8015, 240×240 tiled, MPP field 0.4967.
- IFD1 1024×341, stripped thumbnail; exclude.
- IFD2 5999×2003 and IFD3 2999×1001, 240×240 tiled; pyramid levels.
- IFD4 391×381, stripped, subfile type 1 (label); IFD5 1280×431, stripped, subfile type 9 (overview). Exclude.
See https://openslide.org/formats/aperio/ for layout. Baseline MPP and dimension-ratio arithmetic provide an independent metadata consistency check, not physical stage calibration.

## Reproduce

Extract only the specified archive member and confirm input SHA-256. Acquire the JARs from the URLs and verify hashes in the original package. Run for each JAR:

```
java -Dfile.encoding=UTF-8 -cp bioformats.jar loci.formats.tools.ImageInfo -nopix -omexml-only -no-upgrade svs/239551.svs
java -Dfile.encoding=UTF-8 -cp bioformats.jar loci.formats.tools.ImageInfo -nopix -noflat -no-upgrade svs/239551.svs
python pyramid_fov_check.py flattened.xml --levels Image:0 Image:1 Image:2
```

Save only the XML section from first stdout (Java logs can precede it). The second command establishes level grouping; not the audit input. results.json records outcomes on full original XML and its digest. The included `*-projection.xml` files retain only selected Image/Pixels attributes of all five series and are deliberately reduced XML snippets, not full OME-schema documents or byte-identical source exports. Both reduced files were independently replayed against the unchanged checker; identical result apart from input SHA-256 for the pass, identical error for the missing-calibration case. 

This tests one real SVS, not real CZI, all file formats, Windows, actual clinical measurements, or any specific experimental image workflow.
