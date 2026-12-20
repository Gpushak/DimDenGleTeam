"""Bundle the tested debug APK, documentation and built web client."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import sys

root = Path(__file__).resolve().parents[1]
apk = root / "android/app/build/outputs/apk/debug/app-debug.apk"
dist = root / "web/dist"
if not apk.is_file() or not (dist / "index.html").is_file():
    sys.exit("Build Android assembleDebug and run npm run build in web first")

files = {
    "Qwentory-debug.apk": apk,
    "README.md": root / "README.md",
    "firmware/weight_module/README.md": root / "firmware/weight_module/README.md",
}
for folder in (root / "docs", dist):
    for path in folder.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".md", ".png", ".json", ".html", ".css", ".js", ".svg", ".ico"}:
            files[path.relative_to(root).as_posix()] = path

target = root / "build/qwentory-demo.zip"
target.parent.mkdir(exist_ok=True)
with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
    hashes = []
    for name, path in sorted(files.items()):
        data = path.read_bytes()
        archive.writestr(name, data)
        hashes.append(f"{sha256(data).hexdigest()}  {name}")
    archive.writestr("SHA256SUMS.txt", "\n".join(hashes) + "\n")
    archive.writestr("START.txt", (
        "Qwentory · Демонстрационная сборка\n"
        "Сервер и исходники: https://github.com/Gpushak/DimDenGleTeam\n"
        "Запустите API из той же версии проекта, затем в каталоге распакованного архива\n"
        "выполните python -m http.server 4173 --bind 127.0.0.1 --directory web/dist\n"
        "Откройте http://127.0.0.1:4173/ или установите Qwentory-debug.apk в Android Emulator.\n"
        "В docs/demo.md приведены шаги проверки. Ссылки на исходники в Markdown относятся к репозиторию.\n"
    ))
print(target)
