"""Geometry is XYZ. Geographic order is always longitude, latitude, height."""

import os
import re
import tempfile
from dataclasses import dataclass, field, replace
from functools import lru_cache
from math import cos, isfinite, radians, sin
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from defusedxml.ElementTree import fromstring
from pyproj import CRS, Geod, Transformer

import dwg

ZONES = [*range(3121, 3126), *range(25391, 25396), 32650, 32651, 32652, 4326]
GEOD = Geod(ellps="WGS84")
DEFAULT = "#ed572b"


@dataclass
class Shape:
    name: str
    layer: str
    kind: str
    raw: list
    color: str = DEFAULT
    pts: list = field(default_factory=list)
    original: list = field(default_factory=list)
    visible: bool = True
    locked: bool = False
    source: str = ""
    crs: str = ""
    width: float = 2.5
    folder: str = ""
    image: str = ""
    description: str = ""
    fill: str = ""
    alpha: int = 52


@dataclass
class Drawing:
    shapes: list
    issues: list = field(default_factory=list)
    units: str = ""
    factor: float = 1
    hint: int | None = None


def bounds(points):
    x, y, *_ = zip(*points)
    return min(x), min(y), max(x), max(y)


def center(points):
    a, b, c, d = bounds(points)
    return (a + c) / 2, (b + d) / 2


def check(points):
    if not all(
        -180 <= x <= 180 and -85.051 <= y <= 85.051 and isfinite(z)
        for x, y, z in points
    ):
        raise ValueError(
            "Outside the map extent. Check coordinate order, units and zone."
        )
    return points


def inside(x, y):
    return 115 <= x <= 128 and 4 <= y <= 22


@lru_cache(maxsize=64)
def operation(src, dst):
    return Transformer.from_crs(src, dst, always_xy=True, allow_ballpark=False)


def convert(points, src, dst):
    xs, ys, zs = zip(*points)
    x, y = operation(src, dst).transform(xs, ys, errcheck=True)
    return list(zip(x, y, zs))


def plane(lon, lat):
    return f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m +type=crs"


def place(drawing, code, factor=1, anchor=None):
    """Local drawing origin for placement is the extent centre."""
    x0, y0 = center(p for s in drawing.shapes for p in s.raw) if anchor else (0, 0)
    src = plane(*anchor) if anchor else code
    label = f"Local @ {anchor[0]:.6f}, {anchor[1]:.6f}" if anchor else f"EPSG:{code}"
    result = []
    for s in drawing.shapes:
        raw = [((x - x0) * factor, (y - y0) * factor, z * factor) for x, y, z in s.raw]
        pts = check(convert(raw, src, 4326))
        result.append(replace(s, pts=pts, original=pts, crs=label))
    return result


def candidates(drawing):
    a, b, c, d = bounds(p for s in drawing.shapes for p in s.raw)
    matches = []
    for code in ZONES:
        try:
            f = 1 if code == 4326 else drawing.factor
            pts = check(convert([(a * f, b * f, 0), (c * f, d * f, 0)], code, 4326))
            if all(inside(x, y) for x, y, z in pts):
                matches.append(code)
        except (RuntimeError, ValueError, ArithmeticError):
            # An invalid placement is not a candidate for this drawing.
            pass
    return matches


def adjust(shapes, east=0, north=0, angle=0, scale=1):
    if scale <= 0:
        raise ValueError("Use a positive scale factor.")
    proj = plane(*center(p for s in shapes for p in s.pts))
    a, b = scale * cos(radians(angle)), scale * sin(radians(angle))
    result = []
    for s in shapes:
        xy = convert(s.pts, 4326, proj)
        moved = [(a * x - b * y + east, b * x + a * y + north, z) for x, y, z in xy]
        result.append(check(convert(moved, proj, 4326)))
    return result


def read_dxf(path):
    import ezdxf
    from ezdxf import colors, units

    doc = ezdxf.readfile(path)
    model = doc.modelspace()
    try:
        factor = units.conversion_factor(doc.units, units.M) if doc.units else 1
    except (TypeError, ValueError, LookupError, ArithmeticError) as e:
        raise ValueError("Unsupported drawing units. Save a copy in metres.") from e
    drawing = Drawing(
        [],
        ["Model space only. CAD styles, text layout and metadata may change."],
        units.unit_name(doc.units),
        factor,
    )
    try:
        geo = model.get_geodata()
        if geo:
            drawing.hint = geo.get_crs()[0]
            drawing.issues.append(
                "GEODATA code is a hint. Local grid transforms are not applied."
            )
    except Exception:  # noqa: BLE001 - malformed third-party GEODATA is optional
        drawing.issues.append(
            "Could not read GEODATA. Verify the drawing grid manually."
        )
    for e in model:
        k = e.dxftype()
        layer = e.dxf.layer
        name = f"{k.title()} {e.dxf.handle}"
        try:
            if k == "POINT":
                pts = [e.dxf.location]
            elif k == "LINE":
                pts = [e.dxf.start, e.dxf.end]
            elif k in ("TEXT", "MTEXT"):
                name = e.plain_text()
                pts = [e.ocs().to_wcs(e.dxf.insert) if k == "TEXT" else e.dxf.insert]
                k = "TEXT"
            elif k in ("CIRCLE", "ARC", "LWPOLYLINE", "POLYLINE"):
                if k == "POLYLINE" and (e.is_poly_face_mesh or e.is_polygon_mesh):
                    raise ValueError("Mesh")
                closed = k == "CIRCLE" or bool(getattr(e, "is_closed", False))
                if k in ("CIRCLE", "ARC") or e.has_arc:
                    from ezdxf.path import make_path

                    pts = list(make_path(e).flattening(0.02 / factor))
                    drawing.issues.append(
                        f"{name} approximated as segments (target flatness 2 cm at declared units)."
                    )
                else:
                    pts = list(
                        e.vertices_in_wcs() if k == "LWPOLYLINE" else e.points_in_wcs()
                    )
                k = "POLYGON" if closed else "LINE"
            else:
                drawing.issues.append(f"Omitted unsupported {name}.")
                continue
            pts = [tuple(map(float, p)) for p in pts]
            if k == "POLYGON" and pts and pts[0] == pts[-1]:
                pts.pop()
            validate(k, pts)
            table = doc.layers.get(layer) if layer in doc.layers else None
            aci = e.dxf.color
            if aci == 256 and table:
                aci = table.color
            rgb = (
                e.rgb
                or (table.rgb if table and e.dxf.color == 256 else None)
                or (colors.aci2rgb(aci) if 0 < aci < 256 else None)
            )
            color = "#" + bytes(rgb).hex() if rgb else DEFAULT
            drawing.shapes.append(
                Shape(
                    name,
                    layer,
                    k,
                    pts,
                    color,
                    visible=not table or not (table.is_off() or table.is_frozen()),
                    locked=bool(table and table.is_locked()),
                )
            )
        except Exception as exc:  # noqa: BLE001 - isolate and report each failed CAD entity
            drawing.issues.append(f"Omitted {name} ({k}) — {exc}")
    return drawing


def validate(kind, pts):
    n = {"LINE": 2, "POLYGON": 3}.get(kind, 1)
    if len({p[:2] for p in pts}) < n or not all(isfinite(v) for p in pts for v in p):
        raise ValueError("Invalid or insufficient distinct vertices")
    if n == 1 and len(pts) != 1:
        raise ValueError("Expected a single point")


def read_kml(path):
    drawing = Drawing(
        [],
        [
            "Only basic geometry and line styling are read. Icons, links, time, altitude modes and extended attributes do not transfer."
        ],
    )
    if path.suffix.lower() == ".kmz":
        with ZipFile(path) as z:
            files = [f for f in z.infolist() if f.filename.lower().endswith(".kml")]
            if not files or any(f.file_size > 50_000_000 for f in files):
                raise ValueError("KMZ needs a KML document below 50 MB.")
            if len(files) > 1:
                drawing.issues.append(
                    "Additional KML documents omitted. Import separately."
                )
            data = z.read(
                next((f for f in files if f.filename.lower() == "doc.kml"), files[0])
            )
    else:
        data = path.read_bytes()
    root = fromstring(data, forbid_dtd=True)
    for e in root.iter():
        e.tag = e.tag.split("}")[-1]
    styles = {"#" + e.get("id"): e for e in root.iter("Style") if e.get("id")}

    def walk(node, folder="", show=True):
        show = show and node.findtext("visibility") != "0"
        if node.tag == "Folder":
            folder = (folder + "/" + node.findtext("name", "Folder")).strip("/")
        if node.tag == "Placemark":
            name = node.findtext("name") or f"Object {len(drawing.shapes) + 1}"
            style = node.find("Style")
            if style is None:
                style = styles.get(node.findtext("styleUrl"))
            color, width = DEFAULT, 2.5
            fill, alpha = "", 52
            if style is not None:
                poly = style.findtext("PolyStyle/color", "").strip()
                if re.fullmatch("[0-9a-fA-F]{8}", poly):
                    fill = "#" + poly[6:] + poly[4:6] + poly[2:4]
                    alpha = int(poly[:2], 16)
                if style.findtext("PolyStyle/fill") == "0":
                    alpha = 0
                abgr = style.findtext("LineStyle/color", "").strip()
                if re.fullmatch("[0-9a-fA-F]{8}", abgr):
                    color = "#" + abgr[6:] + abgr[4:6] + abgr[2:4]
                try:
                    width = min(
                        12, max(1, float(style.findtext("LineStyle/width", "2.5")))
                    )
                except ValueError:
                    drawing.issues.append(f"{name} — invalid line width.")
            kinds = {"Polygon": "POLYGON", "LineString": "LINE", "Point": "POINT"}
            geoms = [e for e in node.iter() if e.tag in kinds]
            if not geoms or any(
                e.tag in ("Model", "Track", "MultiTrack") for e in node.iter()
            ):
                drawing.issues.append(
                    f"{name} — omitted unsupported or empty geometry."
                )
            for g in geoms:
                try:
                    if g.find("innerBoundaryIs") is not None:
                        raise ValueError("Polygon with holes needs a different editor")
                    pts = []
                    for v in g.findtext(".//coordinates", "").split():
                        x, y, *z = map(float, v.split(","))
                        pts.append((x, y, z[0] if z else 0.0))
                    kind = kinds[g.tag]
                    if kind == "POLYGON":
                        if not pts or pts[0] != pts[-1]:
                            raise ValueError("Unclosed polygon")
                        pts.pop()
                    validate(kind, pts)
                    drawing.shapes.append(
                        Shape(
                            name,
                            folder or "Objects",
                            kind,
                            check(pts),
                            color,
                            visible=show,
                            width=width,
                            description=node.findtext("description", ""),
                            fill=fill,
                            alpha=alpha,
                        )
                    )
                except (ValueError, IndexError, TypeError) as exc:
                    drawing.issues.append(f"Omitted {name} — {exc}")
        elif node.tag in (
            "GroundOverlay",
            "ScreenOverlay",
            "PhotoOverlay",
            "NetworkLink",
        ):
            drawing.issues.append(f"Omitted {node.tag}.")
        else:
            for child in node:
                walk(child, folder, show)

    walk(root)
    drawing.shapes = place(drawing, 4326)
    return drawing


def read(path):
    path = Path(path).resolve()
    suffix = path.suffix.lower()
    if suffix not in (".kml", ".kmz", ".dxf", ".dwg"):
        raise ValueError("Import DXF, KML or KMZ. For DWG, save a DXF copy first.")
    if suffix == ".dwg":
        if not path.exists():
            raise ValueError("DWG file not found")
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder) / "bridge.dxf"
            dwg.run(path, tmp)
            drawing = read_dxf(tmp)
            drawing.issues.append(
                "Imported via AutoCAD 2021. External references are not loaded into the editor."
            )
    else:
        drawing = read_dxf(path) if suffix == ".dxf" else read_kml(path)
    if not drawing.shapes:
        raise ValueError("No supported geometry. " + " ".join(drawing.issues[:5]))
    for s in drawing.shapes:
        s.source = str(path)
    return drawing


def write_kml(path, shapes, compressed):
    root = ET.Element("kml", xmlns="http://www.opengis.net/kml/2.2")
    doc = ET.SubElement(root, "Document")
    folders = {"": doc}
    sub = ET.SubElement
    for s in shapes:
        key = ""
        for part in s.layer.split("/"):
            parent = folders[key]
            key += "/" + part
            if key not in folders:
                folders[key] = sub(parent, "Folder")
                sub(folders[key], "name").text = part
        pm = sub(folders[key], "Placemark")
        sub(pm, "name").text = s.name
        sub(pm, "visibility").text = str(int(s.visible))
        if s.description:
            sub(pm, "description").text = s.description
        style = sub(pm, "Style")
        pen = sub(style, "LineStyle")
        bgr = s.color[5:] + s.color[3:5] + s.color[1:3]
        sub(pen, "color").text = "ff" + bgr
        sub(pen, "width").text = str(s.width)
        if s.kind == "POLYGON":
            fill = s.fill or s.color
            sub(sub(style, "PolyStyle"), "color").text = (
                f"{s.alpha:02x}" + fill[5:] + fill[3:5] + fill[1:3]
            )
        pts = check(s.pts)
        g = sub(pm, {"LINE": "LineString", "POLYGON": "Polygon"}.get(s.kind, "Point"))
        if any(p[2] for p in pts):
            sub(g, "altitudeMode").text = "absolute"
        if s.kind == "POLYGON":
            g = sub(sub(g, "outerBoundaryIs"), "LinearRing")
            pts = pts + [pts[0]]
        sub(g, "coordinates").text = " ".join(
            f"{x:.12f},{y:.12f},{z}" for x, y, z in pts
        )
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    fromstring(data)
    if compressed:
        with ZipFile(path, "w", ZIP_DEFLATED) as archive:
            archive.writestr("doc.kml", data)
    else:
        path.write_bytes(data)


def write_dxf(path, shapes, code):
    import ezdxf

    doc = ezdxf.new("R2018", units=6)
    if not CRS(code).is_projected or CRS(code).axis_info[0].unit_conversion_factor != 1:
        raise ValueError("Choose a projected system in metres.")
    model = doc.modelspace()
    names = {}
    for s in shapes:
        pts = convert(s.pts, 4326, code)
        if s.layer not in names:
            base = re.sub(r'[<>/\\":;?*|=,\x00-\x1f]', "_", s.layer)[:230] or "Objects"
            layer = base
            counter = 1
            while layer.lower() in (v.lower() for v in names.values()):
                counter += 1
                layer = f"{base}_{counter}"
            names[s.layer] = layer
            if layer not in doc.layers:
                doc.layers.add(layer)
        attrs = {"layer": names[s.layer], "true_color": int(s.color[1:], 16)}
        if s.kind == "TEXT":
            model.add_text(s.name, height=2.5, dxfattribs=attrs).set_placement(pts[0])
        elif s.kind == "POINT":
            model.add_point(pts[0], dxfattribs=attrs)
        elif s.kind == "LINE" and len(pts) == 2:
            model.add_line(*pts, dxfattribs=attrs)
        else:
            poly = model.add_polyline3d(
                pts, close=s.kind == "POLYGON", dxfattribs=attrs
            )
            for vertex in poly.vertices:
                vertex.dxf.true_color = attrs["true_color"]
    doc.saveas(path)


def atomic(path, writer, sources=()):
    path = Path(path).resolve()
    if any(
        p
        and (
            path == Path(p).resolve()
            or (path.exists() and Path(p).exists() and path.samefile(p))
        )
        for p in set(sources)
    ):
        raise ValueError("Choose a new filename to protect the original source.")
    with tempfile.NamedTemporaryFile(
        dir=path.parent, suffix=path.suffix, delete=False
    ) as f:
        tmp = Path(f.name)
    try:
        writer(tmp)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def export(path, shapes, code=32651, sources=()):
    ext = Path(path).suffix.lower()
    if not shapes or ext not in (".dxf", ".kml", ".kmz", ".dwg"):
        raise ValueError("Select objects and a supported output format.")

    def write(tmp):
        if ext == ".dwg":
            with tempfile.TemporaryDirectory() as folder:
                bridge = Path(folder) / "bridge.dxf"
                write_dxf(bridge, shapes, code)
                dwg.run(bridge, tmp)
        elif ext == ".dxf":
            write_dxf(tmp, shapes, code)
        else:
            write_kml(tmp, shapes, ext == ".kmz")

    atomic(path, write, [*sources, *(s.source for s in shapes)])
