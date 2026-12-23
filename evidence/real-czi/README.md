# Real CZI reproduction and native CI
December 23, 2026. This directory holds the CZI evidence files of the supplement. Original Pyramid FOV Check source ZIP unchanged, SHA-256 f724df58e0d6a958ca7f201f7e4c33ba2559d41a920b2a35b98fc8bdc785a9c5.

## Independent test
Source: AllenCellModeling/aicspylibczi public test resource [Multiscene_CZI_3Scenes.czi](https://github.com/AllenCellModeling/aicspylibczi/blob/418b4ff0a83c615e11acb80179906fd6b73493e3/aicspylibczi/tests/resources/Multiscene_CZI_3Scenes.czi), commit 418b4ff0a83c615e11acb80179906fd6b73493e3, 6,113,888 bytes. SHA-256 92869e25e363e8dd426113a46e85c9b9760f8e53ca8c0d06a7421f3f42fb421f. A genuine public CZI-format test resource, not the simulated FakeReader input; no claim about the provenance of its pixels beyond the linked public repository. The sample, image data and full upstream metadata are not redistributed. The XML projections contain only selected factual fields; not full schema documents. Original XML hashes in results, replayed projections agree apart from hash.

Actual Bio-Formats 8.5.0 and 9.0.0 JARs, pinned same hashes as previous package, Java 21 on Debian 13 amd64. Both native nonflattened runs show 3 series, first two with 2 resolutions each. Independently audit flattened Image:0+1 and Image:2+3, excluding Image:4 (standalone series, do not conflate it with lower level).

| Group | Pixel dimensions | 8.5.0 FOV µm | 9.0.0 FOV µm |
|---|---|---|---|
| Image:0 / Image:1 | 487×486 / 243×243 | 48.7×48.6 / 24.3×24.3 | 48.7×48.6 / 48.7×48.6 |
| Image:2 / Image:3 | 1408×1177 / 704×588 | 140.8×117.7 / 70.4×58.8 | 140.8×117.7 / 140.8×117.7 |

Old exit 1 on both pairs (near 50% extent loss), new exit 0 on both. Neither indicates absolute instrument calibration. The real SVS sample earlier had a *missing* calibration instead (exit 2), not this numeric disagreement. Source issue and release: https://github.com/ome/bioformats/pull/4479 ; https://www.openmicroscopy.org/2026/12/15/bio-formats-9-0-0.html.

## CI
`ci/verify_czi.py` is at the repository root's `ci/` and `.github/workflows/native-czi.yml` is in the workflow directory. This workflow includes the same 6 offline unit-test combinations as the existing original `test.yml`, plus two native CZI jobs. The original `test.yml` is kept as well. Native jobs require Java 21 and network to download three checksum-pinned external files. No credentials, no repository modification by script, no image uploads. See the workflow badges in the root README for the GitHub Actions results.
 
Run locally against the original checker:
```
python ci/verify_czi.py
```
Or use the same already downloaded artifacts: `python ci/verify_czi.py --fixture Multiscene_CZI_3Scenes.czi --bf8 bf8.jar --bf9 bf9.jar`. All inputs hashed before use. The native runner checks grouping plus exit codes and per-axis values; uses temporary directories; emits numeric results with source XML hashes, not original metadata. The script has been run successfully in Linux using the pinned files. This is a metadata/structural consistency test, not a physical calibration test.

`SHA256SUMS.supplement-original` is the supplement's original manifest, with paths relative to the supplement root. `SHA256SUMS` lists the same digests with repository-relative paths and can be checked from the repository root with `sha256sum -c evidence/real-czi/SHA256SUMS`; the two files changed during the merge (this README and the workflow, which gained `PYTHONUTF8`) are kept as comments.
