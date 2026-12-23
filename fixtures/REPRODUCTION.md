# Evidence and reproduction

Source: official [FakeReader documentation](https://docs.openmicroscopy.org/bio-formats/6.7.0/developers/generating-test-images.html). A zero-byte filename encodes a simulated pyramid: X=1024, Y=512, three resolutions, factor 2, X pitch 0.25 µm, Y pitch 0.5 µm. The filename is created by the included reproduction script.

Download the official [8.5.0 GitHub release JAR](https://github.com/ome/bioformats/releases/download/v8.5.0/bioformats_package.jar) and [9.0.0 Maven Central package JAR](https://repo.maven.apache.org/maven2/org/openmicroscopy/bioformats_package/9.0.0/bioformats_package-9.0.0.jar) yourself. The script checks the exact observed SHA-256 before execution. These are local acquisition hashes, not an assertion of a publisher signature.

```sh
python fixtures/reproduce.py 8.5.0 /path/to/bioformats-8.jar old.xml
python fixtures/reproduce.py 9.0.0 /path/to/bioformats-9.jar new.xml
python pyramid_fov_check.py old.xml --levels Image:0 Image:1 Image:2
python pyramid_fov_check.py new.xml --levels Image:0 Image:1 Image:2
```

Observed with Debian 13 amd64, Java 21.0.13.1, December 23, 2026:
- 8.5.0 build 2026-03-18, VCS 877c317e4e396381dc76e56c1539b24947f71dce.
- 9.0.0 build 2026-12-14, VCS 8683f316a394f145f567bf7078de9f5c6309c894.
- Both used actual `loci.formats.tools.ImageInfo -nopix -omexml-only -no-upgrade`. The original command emitted debug logging before the XML; only the complete XML document was extracted, with a final newline. No changes to XML attributes.
- Both files are generated metadata from simulated images, not vendor files or microscopy measurements. No private image data.

The original observed JAR and XML SHA-256 hashes are recorded separately.
