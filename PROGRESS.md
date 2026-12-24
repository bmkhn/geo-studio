# Development status · initial Windows build

Read SPEC.md as the authoritative requirements. README.md covers setup, use, external software and conversion limits. Working name Geo Studio. No installer yet.

## Working

- Model-space DXF, KML and KMZ import/export. Optional DWG via installed AutoCAD 2021 Core Console, no redistributed CAD engine. Temporary staging, protected source paths, warnings and atomic replacement.
- Explicit per-import placement with ranked extent candidates, local placement, regional EPSG presets, metric transforms and geodesic inspection. Interactive north-up street map, offline regional outlines, coordinate navigation and adjustable panels.
- Explorer by source/layer/object, filtering, visibility, locks, multi-selection, select same type, colour, rename, drag movement, numeric rotation/scale/offsets, reset, comparison, 40-step history and editable workspace files.
- Draggable fixed-ratio capture, seven complete sheet sizes, editable side panel, north, centre, scale, attribution and PNG/JPEG/clipboard output.

## Decisions and limits

Native PySide6 Widgets avoids a bundled browser and server. Python 3.14 x64, PySide6 Essentials 6.12.1, pyproj 3.8, ezdxf 1.4.5 and defusedxml 0.7.1 tested. Raw XYZ and baseline vertices remain separate from edited double-precision WGS 84 vertices. PROJ uses XY order with ballpark operations disabled. Adjustments use a local azimuthal equidistant plane around the selection extent centre. Web Mercator is for display. Background workers handle file conversion. Candidate switches, workspace I/O and edits still run on the UI thread.

DWG depends on the installed console and its licence. CAD re-export builds a new model with the supported subset. No Xref resolution or original block preservation. Multiple KML folders use slash-delimited paths. Imports of the same source path share an explorer branch. Basic validation only. Units overrides do not recompute curve sampling. No automatic CRS reassignment after edits. Offline land is generalized and excludes interior water. Street coverage depends on provider availability. ESA WorldCover 2021 satellite tiles via Terrascope, 10 m resolution with regional fallback in gaps. Six live Manila tiles loaded and a satellite sheet rendered. See README for attribution.

## Validation

- Run `.venv\Scripts\python.exe -m unittest -v` and `.venv\Scripts\python.exe smoke_editor.py` from the repo. Five synthetic core tests passed. UTM 51N easting 500000 and northing 0 maps to 123°E, 0°. Regional CRS round trips, ambiguity, local alignment, unsupported entities, source protection and adjusted DXF → KMZ → KML → DXF tested. Round trips do not establish independent datum accuracy.
- Windows Qt hidden-window test passed placement, mouse drag, multiple selection, rotation, scaling, undo/redo, KMZ export dialog, workspace reopen, PNG write/read at all seven dimensions and JPEG composition dialog at 1085 × 740. Verified native entry point and pip dependency consistency. Online viewport loaded 12 street tiles with no failures in one check. Light, dark and composed previews inspected.
- Installed AutoCAD 2021 Core Console AUDIT reported zero errors on a synthetic DXF after matching vertex colours. KML → DWG → geographic point check passed. Three adjusted lines round-tripped via DWG within 1 mm. Google Earth Pro started with a synthetic KMZ, but rendering was not verified. No real customer files or independent Philippine survey controls tested. Clipboard and prolonged manual use still need verification.
- One Windows run with 1,000 synthetic two-vertex lines took 57 ms to place and write KMZ, 339 ms to import and populate the explorer, 228 ms to transform and repaint, and 710 ms for ten zoom repaints. Initial targets for this fixture are under 1 s for import and export and under 50 ms per interactive update. Interactive target missed. No cold-start or idle-memory benchmark yet.

## Next

1. Test representative real drawings and independent PRS92/Luzon control, KML display in Earth Pro, blocks, holes, elevation and unit overrides. Improve cached drawing and drag performance.
2. Add snapping, reference alignment, advanced vertex editing, groups, advanced selection, custom grids and explicit reassignment with edit safeguards.
3. Evaluate higher-resolution satellite and hybrid providers, then extend sheet layout, annotations, legends, custom dimensions and PDF. Add autosave, batch tools, cancellation and packaging with dependency licence review.
Final verification passed Ruff, pip check and the native entry-point smoke test. Worker and per-entity CAD exceptions are reported separately.

Drawing update · Run .venv\Scripts\python smoke_drawing.py. Passed placemark, polygon, path, two-corner embedded image, distance, flat folder moves, collapsed checkbox state, capture fit and workspace reopening. Folder organization is workspace-only. No nested custom folders, image georeferencing or vector image export.

## Regional editing update

Philippines / Palawan view bounds and optional Shortbread vector layers plus Terrarium hillshade. Regional land masks added subsequently. No 3D terrain. Tiles are view-driven, decoded in background workers and cached. Earlier regional bounding boxes superseded by the masks below. No measured startup speedup claimed. Six overlay tiles rendered in a Manila viewport. Run Setup.cmd for new environments (mapbox-vector-tile and Shapely). Run smoke_vertices.py in addition to earlier tests. It checks regional limits, native right-click actions, vertex insert/remove, multi-drag, transforms, undo and property editing. Vertex editing applies to one object at a time. Remaining priorities include snapping and exact reference alignment.
Properties is now a nonmodal editing session with a single undo boundary. Cancel rolls back changes. Vertex gestures, numeric adjustments, moves and style changes are staged. Windows smoke tests passed.

## Workspace redesign

File commands and map tools now use separate rows. The task row changes for placement, Properties and map capture. The left pane manages objects and folders. The right pane groups selection, region, map, overlays and coordinate navigation. F1 shows controls. Properties offers Shape, Style and Details with live preview, numeric transforms and measurements. OK creates a single history step, Cancel restores geometry and style. Within Properties undo is for geometry only. Simple KML/KMZ descriptions and polygon fills round-trip.

QA covers six core tests plus smoke_editor.py, smoke_drawing.py and smoke_vertices.py. Checks include new vertex insertion after a selected point, right-click deletion, Esc, restoration of styling, accepted edits and undo. Visual review at 1380 × 860 and 1100 × 680 in Windows Qt. Real drawing usability and Google Earth Pro side-by-side comparison still need evaluation.

## Strict regional masks and right-click deletion

Separate Palawan and Philippines WKB masks replace world land geometry. Sources PHL-ADM0-24100683 and PHL-ADM2-2640588 (Palawan 2640588B20950743061684). Simplification tolerance 8e-8 normalized units. STRtree filters street, satellite, terrain and Shortbread requests. Switching region clears in-memory tiles and aborts unneeded requests. Old disk cache expires normally. Geometry exports remain uncut. smoke_regions.py checks both modes without network. At 800 × 750, home views had 8/12 eligible tiles for Philippines at z6 and 7/12 for Palawan at z7. Timing depends on caching and network. smoke_vertices.py covers selected-point deletion on empty space, over a different point, and no deletion on pan or when nothing is selected.
