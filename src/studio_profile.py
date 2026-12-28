"""Read stock H3C project settings using an isolated Bambu Studio CLI run."""

import json
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile


def _resolve(folder: Path, name: str) -> dict:
    """Apply base presets, included templates, then the preset's own values."""
    preset = json.loads((folder / f"{name}.json").read_bytes())
    parent = preset.pop("inherits", None)
    values = _resolve(folder, parent) if parent else {}
    for template in preset.pop("include", []):
        values.update(_resolve(folder, template))
    values.update(preset)
    return values


def studio_defaults(studio: Path, profiles: Path) -> dict:
    """Use the Studio executable and its Resources/profiles/BBL directory."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        (work / "data").mkdir()
        for kind, name, key in (
            ("machine", "Bambu Lab H3C 0.4 nozzle", "printer_settings_id"),
            ("process", "0.20mm Standard @BBL H3C", "print_settings_id"),
            ("filament", "Bambu PLA Matte @BBL H3C", "filament_settings_id"),
        ):
            values = _resolve(profiles / kind, name)
            values[key] = [name] if kind == "filament" else name
            (work / f"{kind}.json").write_text(json.dumps(values), encoding="utf-8")

        # Studio 2.9 populates the H3C nozzle slots only when slicing. A plain
        # --export-settings yields an empty inventory and an unusable project.
        (work / "probe.obj").write_text(
            "v 0 0 0\nv 10 0 0\nv 0 10 0\nv 0 0 1\n"
            "f 1 3 2\nf 1 2 4\nf 2 3 4\nf 3 1 4\n",
            encoding="ascii",
        )
        result = subprocess.run(
            [
                str(studio.resolve()), "--datadir", str(work / "data"),
                "--outputdir", str(work), "--load-settings", "machine.json;process.json",
                "--load-filaments", "filament.json", "--arrange", "1", "--orient", "0",
                "--slice", "0", "--export-3mf", "probe.3mf", "probe.obj",
            ],
            cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90,
        )
        if result.returncode or not (work / "probe.3mf").is_file():
            raise RuntimeError(f"Studio profile export failed: {result.stdout.decode(errors='replace')}")
        with ZipFile(work / "probe.3mf") as archive:
            settings = json.loads(archive.read("Metadata/project_settings.config"))
        if settings.get("printer_model") != "Bambu Lab H3C" or not settings.get("extruder_nozzle_slot"):
            raise ValueError("Studio did not populate an H3C nozzle inventory")
        return settings
