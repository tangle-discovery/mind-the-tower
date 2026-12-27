"""The CAD kernel links against libGL and libX11 even when nothing is drawn. A desktop has them; a bare Linux server or container does not.
rebuild.sh calls this only when they are missing: it puts eight pinned conda-forge files in .venv/xlib, checks each sum, and changes nothing outside this folder.
With root you can do the same with: apt install libgl1 libx11-6 libexpat1"""
import hashlib, io, pathlib, platform, sys, tarfile, urllib.request, zipfile
import zstandard
P = [('libgl-1.7.1-ha4b6fd6_0', 'f99e802130f9abffe8bfd0d49a8a6aca4229facfb0ffab4778eb8a46678a814f'), ('libglx-1.7.1-ha4b6fd6_0', '158da6ed76473cc3e54135f8b1cc3bf4720b793c38f70ea7ae06c5a1477eeb7a'),
     ('libglvnd-1.7.1-ha4b6fd6_0', 'e31c2436dd5bae4f8f4f0d7ec49915f7da258086f6e021ffca655a34fe03aa8e'), ('xorg-libx11-1.8.14-hb83e432_0', '1815dc9900bf3a4678caeb343bccbbc74cd5e5a5ff3f6e0a2c01c5e19cd9d30b'),
     ('libxcb-1.17.0-hb83e432_3', '38021f35547021762c04860d1c9f2d3186b83e090e5f1773216045de06cf10cc'), ('xorg-libxau-1.0.12-h7cc23a3_2', '3ec065b94554dc48a4ca582a960a5484bc166b26e83ce0954653e08d17e8bd53'),
     ('xorg-libxdmcp-1.1.5-h7cc23a3_2', '8a095df9bc1d2e50f2504ce8858a047ae29ea634aad6cc0b43298c63361da6d9'), ('libexpat-2.11.0-hd2095e1_0', 'f81a13d80aa62aa6cba1ab54cce5262eea4f2a05979a0c35d0fe979f0ea94600')]
KEEP = ('libGL.so.1', 'libGLX.so.0', 'libGLdispatch.so.0', 'libX11.so.6', 'libxcb.so.1', 'libXau.so.6', 'libXdmcp.so.6', 'libexpat.so.1')
if platform.system() != 'Linux' or platform.machine() != 'x86_64': sys.exit('The CAD kernel cannot load its graphics libraries. Install OpenGL and X11 for your system and run again.')
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for name, want in P:
    raw = urllib.request.urlopen(f'https://conda.anaconda.org/conda-forge/linux-64/{name}.conda', timeout=60).read()
    if hashlib.sha256(raw).hexdigest() != want: sys.exit(f'{name}: checksum differs, stopping')
    z = zipfile.ZipFile(io.BytesIO(raw)); pkg = next(n for n in z.namelist() if n.startswith('pkg-'))
    t = tarfile.open(fileobj=io.BytesIO(zstandard.ZstdDecompressor().stream_reader(io.BytesIO(z.read(pkg))).read()))
    for m in t.getmembers():
        b = pathlib.PurePosixPath(m.name).name
        if m.isfile() and m.name.startswith('lib/') and any(b.startswith(k) for k in KEEP): (out / next(k for k in KEEP if b.startswith(k))).write_bytes(t.extractfile(m).read())
missing = [k for k in KEEP if not (out / k).exists()]
sys.exit(f'not found in the packages: {missing}' if missing else 0)
