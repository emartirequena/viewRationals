from PyInstaller.utils.hooks import collect_submodules

# madcad.qt picks its Qt backend via importlib.import_module at runtime,
# which PyInstaller's static analysis cannot detect, so collect it explicitly.
hiddenimports = collect_submodules('madcad.qt')
