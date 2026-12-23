# -*- mode: python ; coding: utf-8 -*-

import os
import shutil
import stat
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files


root = Path(SPECPATH)
source_dir = root / "src" / "viewRationals"
app_name = "View Rationals"
app_data = ["settings.txt", "config.json", "NotoMono-Regular.ttf"]

# The process must be DPI aware from the start. Otherwise Windows scales up the
# splash, and it shrinks and moves when Qt enables DPI awareness later.
manifest = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1">
    <application>
      <supportedOS Id="{e2011457-1546-43c5-a5fe-008deee3d3f0}"/>
      <supportedOS Id="{35138b9a-5d96-4fbd-8e2d-a2440225f93a}"/>
      <supportedOS Id="{4a2f28e3-53b9-4441-ba9c-d69d4a4a6e38}"/>
      <supportedOS Id="{1f676c76-80e1-4239-95bb-83d0f6d0da78}"/>
      <supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/>
    </application>
  </compatibility>
  <application xmlns="urn:schemas-microsoft-com:asm.v3">
    <windowsSettings>
      <longPathAware xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">true</longPathAware>
      <dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true/pm</dpiAware>
      <dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">PerMonitor</dpiAwareness>
    </windowsSettings>
  </application>
</assembly>
"""


a = Analysis(
    [str(source_dir / "viewRationals.py")],
    pathex=[str(source_dir)],
    binaries=[],
    datas=[
        *[(str(source_dir / name), ".") for name in app_data],
        *collect_data_files("madcad", includes=["shaders/*", "textures/*"]),
        *collect_data_files("freetype"),
    ],
    hiddenimports=[
        "madcad",
        "madcad.rendering",
        "madcad.qt",
        "madcad.qt.PyQt5",
        "glcontext",
        "PyQt5",
        "numba",
    ],
    hookspath=[str(root)],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["PyQt6"],
    noarchive=False,
)
pyz = PYZ(a.pure)

# Shown by the bootloader before Python starts; viewRationals.py closes it
# with pyi_splash.close() once the main window is visible.
splash = Splash(
    str(root / "icons" / "splash.jpg"),
    binaries=a.binaries,
    datas=a.datas,
    max_img_size=(720, 720),  # physical pixels
    always_on_top=True,
)


def make_exe(name, contents_directory):
    return EXE(
        pyz,
        a.scripts,
        splash,
        [],
        exclude_binaries=True,
        name=name,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        icon=str(root / "icons" / "ojo-naturalista.ico"),
        manifest=manifest,
        contents_directory=contents_directory,
    )


# The app opens its data files relative to the working directory, so they must
# sit next to the executable instead of in _internal.
exe = make_exe(app_name, ".")


def remove_read_only(function, path, _):
    os.chmod(path, stat.S_IWRITE)
    function(path)


# OneDrive marks synced folders as read-only, and PyInstaller then fails with
# "Access denied" when it tries to delete the previous build.
previous_build = Path(DISTPATH) / app_name
if previous_build.exists():
    shutil.rmtree(previous_build, onexc=remove_read_only)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    splash.binaries,
    strip=False,
    upx=False,
    name=app_name,
)

# A second executable for dist\, which loads its libraries from the folder above
# and so starts as fast as the one inside it (no one-file unpacking).
dist_exe = make_exe(f"{app_name}_dist", app_name)
shutil.copy2(dist_exe.name, Path(DISTPATH) / f"{app_name}.exe")

for name in app_data:
    target = Path(DISTPATH) / name
    if not target.exists():  # keep the user's edited settings
        shutil.copy2(source_dir / name, target)
