# Geo Studio

A Windows desktop utility for converting CAD and geographic files, adjusting overlays on a map and preparing vicinity sheets. This is an initial evaluation build. Use copies of trusted drawings and verify results against known control points.

## Start on Windows

1. Install 64-bit Python 3.14 with the Windows py launcher if needed.
2. Double-click **Setup.cmd** once in the repository. It creates a local virtual environment and installs the wheels listed in requirements.txt. Internet access is needed for setup.
3. Double-click **Launch.cmd**. On a machine already set up, only this step is needed.

For startup diagnostics run `.venv\Scripts\python.exe studio.py` in a terminal in this folder. There is no server, account or packaged installer. Core dependencies are Qt Widgets via PySide6 Essentials, pyproj with its local PROJ database, ezdxf and defusedxml.

**DWG is optional.** The program detects an existing, licensed AutoCAD 2021 installation at `C:\Program Files\Autodesk\AutoCAD 2021\accoreconsole.exe`. It runs Core Console on temporary copies, with a 90-second limit per conversion. Activate AutoCAD separately if required. No Autodesk binaries are included. Without this executable, save your drawing as DXF first. DXF, KML, KMZ and editing work independently of AutoCAD and Google Earth.

## First conversion

- Drop one or more files or press **Ctrl+I**. Each CAD import asks for its source grid and units. Preview candidates, verify against control and confirm. Candidates use extents and are never proof. For arbitrary coordinates choose Local, enter a centre as latitude, longitude and refresh. Local north is assumed up. KML and KMZ already use WGS 84.
- Review **Import reports**. Use **Ctrl+E** to convert directly. Choose all, visible or selected objects. Check the destination zone for CAD, which is written in metres. Keep a record of the zone with the file. KML/KMZ output uses WGS 84.
- Drag blank space or right-drag to pan. Scroll to zoom. **F** fits visible geometry. **V** selects. Ctrl-click adds or removes objects. Click a file or layer to select its editable objects. Right-click explorer entries for related actions. Lock reference layers before adjustment.
- Press **M** and drag selected geometry, or enter east/north metres, angle and scale in the Inspector. Positive angles rotate counterclockwise. Scaling changes horizontal dimensions. **Ctrl+Z/Y** undo and redo. Use Show original outlines or reset a selection.
- **Ctrl+S** saves an editable .geostudio workspace, **Ctrl+O** opens it. Workspaces include source paths and coordinate data. Treat them as private when appropriate. Save before closing. No autosave yet.
- **Vicinity map** opens the capture frame. Select a sheet size, position the frame and drag its lower-right handle. Right-drag pans underneath. Compose sheet previews the full page. Edit the side panel and export PNG/JPEG or copy the image. A4, A3 and Letter use landscape pixel dimensions at 300 dpi. Enlarging street tiles does not add detail.

## Coverage and limits

The street layer sends viewed tile coordinates to OpenStreetMap. It requests visible tiles on demand, uses a seven-day local cache and keeps attribution. Respect the [tile policy](https://operations.osmfoundation.org/policies/tiles/) and [copyright and attribution terms](https://www.openstreetmap.org/copyright). Incomplete street coverage blocks sheet output. Switch to Offline for generalized [Natural Earth 1:50m land](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_land.geojson) ([public domain](https://www.naturalearthdata.com/about/terms-of-use/)). These regional outlines have no street detail. The grid is a visual Web Mercator reference. There is no satellite layer yet.

- Common model-space points, lines, simple polylines, closed outlines, text anchors and sampled arcs/circles are supported. Unsupported entities such as block inserts, hatches and dimensions can be omitted. Inspect warnings before relying on output. Explode a copy if necessary. DWG uses the same subset as DXF.
- KML points, lines, simple polygons, basic styles and folder paths transfer. Polygon holes, overlays and linked content are unsupported. Curves become segments. CAD text becomes named geographic points. Styles, names, hierarchy, visibility and elevations have format-specific limitations. No vertical datum conversion.
- PRS92 and Luzon 1911 Philippine zones I–V, WGS 84 longitude/latitude and UTM 50–52N are available. CAD export uses projected grids. Source GEODATA codes are hints only. Check grid factors, local offsets and datum applicability independently. Avoid polar, antimeridian and very wide edits. This build is for visual alignment, not survey certification.

See [PROGRESS.md](PROGRESS.md) for validation and next steps and [SPEC.md](SPEC.md) for the full requirements.
