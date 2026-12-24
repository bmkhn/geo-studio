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
- Choose **Properties** to edit, or press **M** to open Properties in Move mode. Drag the selection or expand Precise adjustments for east/north offsets in metres, counterclockwise rotation and horizontal scale. Press **F1** for controls.
- **Ctrl+S** saves an editable .geostudio workspace, **Ctrl+O** opens it. Workspaces include source paths and coordinate data. Treat them as private when appropriate. Save before closing. No autosave yet.
- **Vicinity map** opens the capture frame. Select a sheet size, position the frame and drag its lower-right handle. Right-drag pans underneath. Compose sheet previews the full page. Edit the side panel and export PNG/JPEG or copy the image. A4, A3 and Letter use landscape pixel dimensions at 300 dpi. Enlarging street tiles does not add detail.

## Coverage and limits

The street layer sends viewed tile coordinates to OpenStreetMap. It requests visible tiles on demand, uses a seven-day local cache and keeps attribution. Respect the [tile policy](https://operations.osmfoundation.org/policies/tiles/) and [copyright and attribution terms](https://www.openstreetmap.org/copyright). Incomplete street coverage blocks sheet output. Switch to Offline for the selected region’s boundary. These regional outlines have no street detail. The grid is a visual Web Mercator reference. Choose **Satellite** under Map settings or in the capture panel for ESA WorldCover 2021 Sentinel-2 true colour. Viewed tile coordinates go to Terrascope. Native imagery is 10 m, tile levels 8–14. Higher zoom magnifies pixels. Gaps, especially offshore, show generalized regional outlines. © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. [Product and citation](https://esa-worldcover.org/en/data-access) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Drawing and organizing

Choose Placemark and click once. For Path or Polygon click vertices, then Finish. Use Back one to correct a point. Right-drag to pan and Esc to cancel. Measure totals WGS 84 geodesic segments without saving an object. Image places a PNG or JPEG under 16 MB between opposite corners. Overlays are embedded in workspaces and drawn on sheets, excluded from vector exports. They are manual, stretched references.

Use New folder, select objects and choose Move to… to organize them without changing CAD layers. Use the arrow to expand a branch and its checkbox for visibility. Fit selected geometry works in the toolbar and in Vicinity map after selecting objects.

- Common model-space points, lines, simple polylines, closed outlines, text anchors and sampled arcs/circles are supported. Unsupported entities such as block inserts, hatches and dimensions can be omitted. Inspect warnings before relying on output. Explode a copy if necessary. DWG uses the same subset as DXF.
- KML points, lines, simple polygons, basic styles and folder paths transfer. Polygon holes, overlays and linked content are unsupported. Curves become segments. CAD text becomes named geographic points. Styles, names, hierarchy, visibility and elevations have format-specific limitations. No vertical datum conversion.
- PRS92 and Luzon 1911 Philippine zones I–V, WGS 84 longitude/latitude and UTM 50–52N are available. CAD export uses projected grids. Source GEODATA codes are hints only. Check grid factors, local offsets and datum applicability independently. Avoid polar, antimeridian and very wide edits. This build is for visual alignment, not survey certification.

See [PROGRESS.md](PROGRESS.md) for validation and next steps and [SPEC.md](SPEC.md) for the full requirements.

## Regions, layers and editing

- Under Map settings choose Philippines only (default) or Palawan only. Home returns to the regional overview. Only the selected land mask loads. The map and vicinity sheets clip background, overlays and geometry to the region. Tiles with no visible intersection are skipped. Providers serve full square tiles, so edge tiles can include data outside the region. Outside pixels are masked. Offshore geometry can be hidden. Import and export retain all source objects, including those outside the view.
- Borders and labels, Places of interest, Roads and Terrain are optional online overlays. Enable them over Satellite or regional outlines for independent control. Street tiles already contain roads and labels. Named points of interest appear from zoom 14 and labels are spaced to reduce overlap. Terrain is 2D hillshade. Enabling these layers sends visible tile coordinates to the providers even over offline outlines. Turn them off for fully offline editing.
- Vector overlays use [OpenStreetMap Shortbread](https://operations.osmfoundation.org/policies/vector/) under the [OSM attribution terms](https://www.openstreetmap.org/copyright). Relief is derived from [Mapzen Terrarium elevations](https://registry.opendata.aws/terrain-tiles/) including NASA SRTM and NOAA data. Reference layers appear on vicinity sheets, not in geometry exports.

## Editing in Properties

1. Select a visible, unlocked object. Right-click it in the map or Objects panel and choose **Properties**, click the selection's Properties button or press **Alt+Enter**. Single selection alone leaves geometry read-only.
2. Under **Shape**, drag a vertex, or click one and click elsewhere to insert after it. Click a segment with no vertex selected to split that segment. Select a handle and right-click anywhere on the map to delete the selection, or select vertices and press Delete or Backspace on the map. Use Ctrl-click to select multiple handles. Coordinates edits one vertex exactly. Drag with the right button to pan.
3. **Move** adjusts the entire object or selection. **Precise adjustments** target highlighted vertices when present, otherwise the whole selection. Multi-object and image editing use Move. Undo and Redo inside Properties step through geometry edits.
4. **Style** controls colour, line width and polygon fill opacity. **Details** holds the source, layer and description for a single object. Descriptions and simple fills transfer to KML/KMZ. CAD output omits them.
5. **OK** commits all draft changes in one undo step. **Cancel** or **Esc** discards the draft. Save your workspace separately to keep the results on disk.

## Boundary credits

Adapted from 2020 [Philippines ADM0](https://www.geoboundaries.org/api/current/gbOpen/PHL/ADM0/) and the Palawan feature of [PHL ADM2](https://www.geoboundaries.org/api/current/gbOpen/PHL/ADM2/) via geoBoundaries, from NAMRIA, PSA and OCHA Philippines. [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/). Reprojected into normalized Web Mercator and simplified for display. These boundaries can differ from current shorelines and are not legal or survey references.
