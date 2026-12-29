"""Build the editable, unsliced Bambu Studio projects from stock local presets."""
import argparse
from collections.abc import Callable
from dataclasses import dataclass, field
import json
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import filament
import geometry
from studio_profile import studio_defaults
from preview import render, thumbnail

ROOT = Path(__file__).resolve().parents[1]
APP = Path("/Applications/BambuStudio.app/Contents")
STUDIO = APP / "MacOS/BambuStudio"
BBL = APP / "Resources/profiles/BBL"
PROCESS = {
    "top_shell_layers": "3", "top_shell_thickness": "0",
    "bottom_shell_layers": "1", "bottom_shell_thickness": "0",
    "wall_generator": "arachne", "wall_loops": "1",
    "top_surface_speed": ["100"]*3,
    "internal_solid_infill_speed": ["120"]*3,
    # 14.7615% puts 0.45 mm lines exactly geometry.LATTICE apart along X and Y.
    "sparse_infill_pattern": "zig-zag", "sparse_infill_density": "14.7615%",
    "minimum_sparse_infill_area": "0", "detect_narrow_internal_solid_infill": "0",
    "elefant_foot_compensation": "0", "ironing_type": "no ironing",
    "brim_type": "no_brim", "skirt_loops": "0", "enable_support": "0",
    "enable_prime_tower": "0", "print_sequence": "by layer",
}


@dataclass(frozen=True)
class Sheet:
    title: str
    project: Path
    picture: Path
    parts: Callable
    process: dict
    preset: str = "Bambu PLA Matte @BBL H3C"
    filament: dict = field(default_factory=dict)
    temperatures: dict = field(default_factory=dict)  # Nozzle °C by the first layer that uses it


SHEETS = {
    "quality": Sheet("H3C calibration", ROOT/"print/H3C-04.3mf", ROOT/"docs/plate.png", geometry.parts, PROCESS),
    "filament": Sheet("H3C filament test", ROOT/"print/H3C-filament.3mf", ROOT/"docs/filament.png",
                      filament.parts, filament.PROCESS, "Generic PLA @BBL H3C", filament.FILAMENT,
                      filament.steps()),
}


def meta(node, **values):
    for key, value in values.items():
        ET.SubElement(node, "metadata", key=key, value=str(value))


def xml(node):
    ET.indent(node)
    return ET.tostring(node, "utf-8", xml_declaration=True)


def models(items, version, title):
    model = ET.Element("model", unit="millimeter", attrib={
        "xml:lang": "en-US", "xmlns": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02",
        "xmlns:BambuStudio": "http://schemas.bambulab.com/package/2021"})
    for name, text in [("Application", f"BambuStudio-{version}"),
                       ("BambuStudio:3mfVersion", "1"), ("Title", title)]:
        ET.SubElement(model, "metadata", name=name).text = text
    resources = ET.SubElement(model, "resources")
    config = ET.Element("config")
    obj_id = str(len(items)+1)
    obj = ET.SubElement(config, "object", id=obj_id)
    meta(obj, name=title, extruder=1)
    ET.SubElement(obj, "metadata", face_count=str(sum(m.num_tri() for _, _, m in items)))
    for i, (name, settings, solid) in enumerate(items, 1):
        mesh = solid.to_mesh64()
        resource = ET.SubElement(resources, "object", id=str(i), type="model")
        body = ET.SubElement(resource, "mesh")
        verts, tris = ET.SubElement(body, "vertices"), ET.SubElement(body, "triangles")
        for x, y, z in mesh.vert_properties:
            ET.SubElement(verts, "vertex", x=f"{x:.7f}", y=f"{y:.7f}", z=f"{z:.7f}")
        for a, b, c in mesh.tri_verts:
            ET.SubElement(tris, "triangle", v1=str(a), v2=str(b), v3=str(c))
        uid = str(uuid5(NAMESPACE_URL, "h3calib/"+name))
        part = ET.SubElement(obj, "part", id=str(i), subtype="normal_part", uuid=uid)
        meta(part, name=name, **settings)
        ET.SubElement(part, "mesh_stat", face_count=str(solid.num_tri()), edges_fixed="0",
                      degenerate_facets="0", facets_removed="0", facets_reversed="0", backwards_edges="0")
    assembly = ET.SubElement(resources, "object", id=obj_id, type="model")
    comp = ET.SubElement(assembly, "components")
    for i in range(1, len(items)+1):
        ET.SubElement(comp, "component", objectid=str(i))
    ET.SubElement(ET.SubElement(model, "build"), "item", objectid=obj_id, printable="1",
                  transform="1 0 0 0 1 0 0 0 1 0 0 0")
    plate = ET.SubElement(config, "plate")
    meta(plate, plater_id=1, plater_name=title, locked="false", filament_map_mode="Auto For Flush",
         filament_maps=1, filament_volume_maps=0, thumbnail_file="Metadata/plate_1.png")
    meta(ET.SubElement(plate, "model_instance"), object_id=obj_id, instance_id=0, identify_id=1)
    ET.SubElement(config, "assemble")
    return xml(model), xml(config)


def nozzle_changes(temperatures):
    """The same command that Studio's own temperature tower writes, stored as custom layer G-code."""
    root = ET.Element("custom_gcodes_per_layer")
    plate = ET.SubElement(root, "plate")
    ET.SubElement(plate, "plate_info", id="1")
    for layer, t in temperatures.items():
        ET.SubElement(plate, "layer", top_z=f"{layer/5:g}", type="4", extruder="1", color="",
                      extra=f"M104 S{t}", gcode=f"M104 S{t}")
    ET.SubElement(plate, "mode", value="SingleExtruder")
    return xml(root)


def build(sheet, studio=STUDIO, profiles=BBL, destination=None):
    items = list(sheet.parts())
    preview = render(geometry.validate(items))
    project = studio_defaults(studio, profiles, sheet.preset)
    changes = [";".join(sorted(k for k, v in part.items() if project[k] != v))
               for part in (sheet.process, sheet.filament)]
    project.update(sheet.process, **sheet.filament, curr_bed_type="Textured PEI Plate",
                   different_settings_to_system=[*changes, ""])
    model, settings = models(items, project["version"], sheet.title)
    types = ET.Element("Types", xmlns="http://schemas.openxmlformats.org/package/2006/content-types")
    for ext, mime in [("rels", "application/vnd.openxmlformats-package.relationships+xml"),
                      ("model", "application/vnd.ms-package.3dmanufacturing-3dmodel+xml"),
                      ("png", "image/png"), ("config", "application/octet-stream")]:
        ET.SubElement(types, "Default", Extension=ext, ContentType=mime)
    rels = ET.Element("Relationships", xmlns="http://schemas.openxmlformats.org/package/2006/relationships")
    ET.SubElement(rels, "Relationship", Id="rel-1", Target="/3D/3dmodel.model",
                  Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel")
    ET.SubElement(rels, "Relationship", Id="rel-2", Target="/Metadata/plate_1.png",
                  Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail")
    files = {
        "Metadata/plate_1.png": thumbnail(preview, 512),
        "[Content_Types].xml": xml(types), "_rels/.rels": xml(rels), "3D/3dmodel.model": model,
        "Metadata/model_settings.config": settings,
        "Metadata/project_settings.config": json.dumps(project, indent=2, sort_keys=True),
    }
    if sheet.temperatures:
        files["Metadata/custom_gcode_per_layer.xml"] = nozzle_changes(sheet.temperatures)
    target = destination or sheet.project
    target.parent.mkdir(exist_ok=True, parents=True)
    with ZipFile(target, "w") as archive:
        for path, data in files.items():
            archive.writestr(ZipInfo(path), data, compress_type=ZIP_DEFLATED)
    if not destination:
        sheet.picture.parent.mkdir(exist_ok=True)
        preview.save(sheet.picture)
    print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", type=Path, default=STUDIO)
    parser.add_argument("--profiles", type=Path, default=BBL)
    parser.add_argument("--sheet", choices=SHEETS, help="Build one sheet instead of both")
    args = parser.parse_args()
    for name in [args.sheet] if args.sheet else SHEETS:
        build(SHEETS[name], args.studio, args.profiles)
