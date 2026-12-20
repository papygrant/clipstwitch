# PyInstaller recipe for the ClipsTwitch Windows application.
#
# Run it through build.ps1 (it prepares the interface and FFmpeg first):
#     pyinstaller packaging/windows/clipstwitch.spec --distpath packaging/windows/output/dist
#
# Result: a folder "ClipsTwitch" with ClipsTwitch.exe and everything it needs. The installer
# (installer.iss) then packs that folder into ClipsTwitch-Setup.exe.

from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules

PACKAGING_DIR = Path(SPECPATH)
REPOSITORY_ROOT = PACKAGING_DIR.parent.parent
BACKEND_DIR = REPOSITORY_ROOT / "backend"
FRONTEND_DIST_DIR = REPOSITORY_ROOT / "frontend" / "dist"
FFMPEG_DIR = PACKAGING_DIR / "ffmpeg"

if not (FRONTEND_DIST_DIR / "index.html").is_file():
    raise SystemExit("Interface absente : lance d'abord 'npm run build' dans frontend/.")

# Read-only files, placed where clipstwitch/runtime.py looks for them (bundle_dir()).
datas = [
    (str(BACKEND_DIR / "assets"), "assets"),
    (str(FRONTEND_DIST_DIR), "frontend"),
]
if FFMPEG_DIR.is_dir():
    datas.append((str(FFMPEG_DIR), "ffmpeg"))

binaries = []
hiddenimports = collect_submodules("clipstwitch") + collect_submodules("uvicorn")

# Libraries that load data files or native code dynamically: take them whole.
for package_name in ("mediapipe", "faster_whisper", "ctranslate2", "yt_dlp", "cv2"):
    try:
        package_datas, package_binaries, package_hiddenimports = collect_all(package_name)
    except Exception as error:  # optional extra not installed: the feature falls back
        print(f"[clipstwitch.spec] {package_name} ignoré : {error}")
        continue
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hiddenimports


def nvidia_runtime_libraries():
    """CUDA libraries from the nvidia-* wheels, kept in nvidia/<package>/bin.

    faster_whisper_transcriber looks for them there to run Whisper on the GPU.
    """
    try:
        import nvidia
    except ImportError:
        return []
    found = []
    for namespace_root in map(Path, nvidia.__path__):
        for library in namespace_root.glob("*/bin/*"):
            if library.suffix.lower() == ".dll" or ".so" in library.name:
                package_name = library.parent.parent.name
                found.append((str(library), f"nvidia/{package_name}/bin"))
    return found


binaries += nvidia_runtime_libraries()

analysis = Analysis(
    [str(BACKEND_DIR / "clipstwitch" / "__main__.py")],
    pathex=[str(BACKEND_DIR)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "pytest"],
    noarchive=False,
)
python_archive = PYZ(analysis.pure)

executable = EXE(
    python_archive,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="ClipsTwitch",
    icon=str(PACKAGING_DIR / "clipstwitch.ico"),
    console=True,  # the window shows the address and closing it quits the application
    upx=False,
)

COLLECT(
    executable,
    analysis.binaries,
    analysis.datas,
    name="ClipsTwitch",
    upx=False,
)
