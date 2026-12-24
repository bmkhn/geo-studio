# MASTER SPECIFICATION — STANDALONE CAD & GEOGRAPHIC CONVERSION STUDIO

## 1. Project Objective

Develop a complete, lightweight, standalone Windows desktop application that combines three primary capabilities:

1. Bidirectional CAD and geographic file conversion.
2. Interactive geographic visualization, alignment, and geometry editing.
3. Professional vicinity map creation.

The application should eliminate repetitive conversions, unnecessary software switching, inconvenient editing workflows, and repetitive map preparation.

The primary workflow is:

**Import → Locate → Inspect → Select → Adjust → Export**

The application is primarily intended for use in the Philippines but must remain general-purpose and data-agnostic.

Do not design the application exclusively around real estate, properties, land parcels, or any particular industry.

It must accommodate survey drawings, engineering plans, infrastructure, road networks, administrative boundaries, project sites, and other geographic and CAD data.

The application is not intended to replace AutoCAD, Google Earth Pro, Global Mapper, or QGIS entirely. It should combine a specific set of frequently needed operations into a convenient, efficient, standalone utility.

## 2. Core Design Philosophy — NON-NEGOTIABLE

The entire reason this application exists is to make the user's life easier.

The usefulness of a tool is meaningless if it is difficult to use, poorly communicated, unnecessarily complicated, or inconvenient to access.

Treat UI and UX as equally important as functionality, accuracy, reliability, and performance.

A feature is not considered complete simply because it works technically. It must also be intuitive, discoverable, responsive, and clearly communicated.

Lightweight does not mean limited, unfinished, oversimplified, or visually outdated.

Lightweight means:

- Efficient resource consumption.
- Fast startup and operation.
- Minimal unnecessary dependencies.
- Focused functionality.
- Minimal workflow friction.
- Reasonable installation size.
- No unnecessary infrastructure.

The application must feel like a polished, thoughtfully designed professional product rather than a collection of technical scripts placed behind a graphical interface.

### Fundamental principles

- The software should absorb complexity rather than transfer it to the user.
- Minimize repetitive actions and unnecessary decisions.
- Provide sensible defaults.
- Remember previous settings.
- Make common operations immediately accessible.
- Clearly communicate what every operation does.
- Prefer intuitive interactions over complicated configuration.
- Keep advanced options available without overwhelming the user.
- Do not introduce complexity merely to increase the feature count.
- Do not remove useful functionality merely to make development easier.
- Evaluate every feature according to whether it genuinely improves the user's workflow.

## 3. User Interface and User Experience

Design a visually appealing, modern, professional desktop interface.

Do not treat visual design as an afterthought.

Establish a consistent design system from the initial implementation.

### 3.1. Visual design requirements

- Consistent typography, spacing, colors, icons, and visual hierarchy.
- Clean and uncluttered layouts.
- Clear distinction between primary and secondary actions.
- Consistent selection, hover, active, disabled, warning, and error states.
- Light and dark themes.
- Resizable and collapsible panels.
- Proper display scaling on different monitor resolutions.
- Readable text and accessible contrast.
- Professional icons with consistent visual styling.
- Avoid generic, outdated, or prototype-looking interfaces.
- Avoid excessive decoration that reduces usable workspace.
- Avoid unnecessarily oversized buttons, cards, and interface elements.
- Prioritize the map and editing workspace.

### 3.2. Proposed interface structure

Use the following as a starting point:

- Top toolbar: Import, export, save, undo, redo, and primary tools.
- Left panel: Object explorer, files, layers, folders, and selection management.
- Center: Interactive geographic map and editing workspace.
- Right panel: Contextual properties, active tool settings, and transformation controls.
- Bottom status bar: Coordinates, coordinate system, selection count, active operation, and application status.

Provide an accessible entry point for the vicinity map creator.

This structure is not a rigid requirement. Improve it if a more intuitive arrangement is available.

### 3.3. Interaction requirements

- Familiar mouse and keyboard interactions.
- Drag-and-drop functionality.
- Right-click context menus.
- Descriptive tooltips.
- Discoverable keyboard shortcuts.
- Contextual controls that appear when needed.
- Immediate visual feedback.
- Helpful empty states.
- Minimal unnecessary confirmation dialogs.
- Clear and actionable error messages.
- Accessible undo and redo.
- Responsive interface during processing.
- Intuitive visual controls with optional precise numerical input.

Users should be able to discover and perform common operations without reading extensive documentation.

### 3.4. Communication requirements

The application must clearly communicate:

- What is currently selected.
- Which tool is active.
- What operation is being performed.
- Whether an operation succeeded or failed.
- What information requires user confirmation.
- What changes will occur before committing a transformation.
- Why an operation is unavailable.
- How to resolve errors and ambiguous coordinate systems.

Do not expose unexplained technical terminology or raw error messages as the primary user-facing explanation.

Provide technical details separately when useful.

### 3.5. Workflow-first development

For every proposed feature, evaluate:

1. Does it reduce the user's workload?
2. Is it easy to discover and understand?
3. Can unnecessary steps be eliminated?
4. Does it communicate its behavior clearly?
5. Is it consistent with the rest of the application?
6. Can the user recover easily from mistakes?

Do not require users to repeatedly configure settings that the application can remember or determine automatically.

## 4. File Import and Bidirectional Conversion

Support importing and exporting:

- DWG
- DXF
- KML
- KMZ

Support bidirectional conversion between CAD and geographic formats, including conversions within each format family.

Examples:

- DWG to KMZ.
- KMZ to DWG.
- DWG to KML.
- KML to DWG.
- DXF to KMZ.
- KMZ to DXF.
- DWG to DXF.
- DXF to DWG.
- KML to KMZ.
- KMZ to KML.

Maintain compatibility with AutoCAD 2021 and Google Earth Pro.

### 4.1. Geometry preservation

Preserve the following wherever supported by the destination format:

- Points.
- Lines.
- Polylines.
- Polygons.
- Open and closed boundaries.
- Circles.
- Arcs.
- Object names.
- Layer names.
- Folder hierarchy.
- Colors.
- Line widths.
- Transparency.
- Text annotations.
- Elevation data.

Use appropriate representations and curve approximation tolerances when converting entities that cannot be represented natively in the destination format.

Never silently discard unsupported entities.

Provide understandable warnings and conversion summaries explaining omitted, approximated, or unsupported data.

Do not claim lossless conversion when the destination format cannot represent the original information.

### 4.2. Import behavior

- Support drag-and-drop importing.
- Support importing multiple files simultaneously.
- Allow additional files to be imported into an existing workspace.
- Keep imported files distinguishable from one another.
- Preserve individual coordinate system assignments.
- Automatically inspect imported data.
- Zoom to valid imported geometry when appropriate.
- Preserve the original source files.

Provide a quick conversion workflow for files that do not require editing.

Do not force users to use the full editing workflow for straightforward conversions.

## 5. Philippine Coordinate System Support

Optimize coordinate system handling for geographic data commonly encountered in the Philippines.

Support:

- PRS92 / Philippines Zones I–V.
- Luzon 1911 / applicable Philippine zones.
- WGS84 geographic coordinates.
- Relevant UTM coordinate systems.
- Custom coordinate systems.
- Local and arbitrary survey coordinates.

Use verified coordinate reference system definitions and appropriate datum transformations.

### 5.1. Intelligent coordinate system detection

When importing CAD data:

1. Inspect available coordinate system metadata.
2. Analyze coordinate ranges.
3. Analyze drawing extents.
4. Inspect available drawing units.
5. Identify plausible coordinate systems.
6. Evaluate possible geographic placements.
7. Determine whether resulting geometry falls within Philippine geographic bounds.
8. Present plausible coordinate system candidates for user confirmation.

Do not claim that a coordinate system has been identified correctly merely because its resulting geometry appears within the Philippines.

Clearly distinguish verified metadata from inferred candidates.

### 5.2. Import status

Clearly distinguish between:

- Recognized coordinate system.
- Plausible but unconfirmed geographic location.
- Multiple possible coordinate systems.
- Coordinates outside Philippine bounds.
- Unknown coordinate system.
- Local coordinates requiring manual placement.
- Invalid or unsupported data.

Provide clear explanations and relevant corrective actions for each condition.

### 5.3. Live coordinate system preview

Allow users to preview alternative coordinate systems directly on the map.

Switching between coordinate system candidates must not require exporting or reimporting the drawing.

When possible:

- Display likely coordinate systems first.
- Preview the resulting geographic placement.
- Automatically navigate to the candidate location.
- Allow convenient comparison between candidates.
- Clearly indicate which candidate is currently active.

Allow manual coordinate system selection and reusable projection presets.

Remember previous settings, but do not blindly apply them to unrelated drawings.

### 5.4. Local coordinates

If a drawing uses arbitrary or local coordinates:

- Preserve its original geometry and dimensions.
- Allow the user to locate the intended geographic area.
- Allow the drawing to be placed manually.
- Support alignment using known reference points.
- Clearly distinguish unreferenced geometry from geographically positioned geometry.

Do not force an invalid geographic interpretation.

## 6. Interactive Geographic Map

Provide an integrated, responsive, two-dimensional geographic map workspace.

The application must not require Google Earth Pro to be running.

### 6.1. Map features

- Satellite imagery.
- Street map.
- Hybrid map with labels.
- Smooth panning and zooming.
- Map rotation.
- North-up reset.
- Location search.
- Coordinate search.
- Live cursor coordinates.
- Scale indicator.
- North indicator.
- Zoom to selected objects.
- Zoom to visible objects.
- Zoom to all imported geometry.
- Adjustable geometry opacity.
- Adjustable polygon fill and outline visibility.
- Optional coordinate grid.

Focus normal map navigation and geographic validation on the Philippines, including surrounding coastal waters.

When imported geometry falls outside the expected geographic area, clearly communicate the issue and allow corrective actions.

Do not unnecessarily restrict legitimate geographic data.

### 6.2. Map imagery requirements

Use legally accessible map imagery.

Comply with provider attribution, usage, caching, and image export requirements.

Prefer imagery sources that do not require mandatory subscriptions or paid APIs.

Do not use unauthorized Google Earth imagery extraction or unsupported integrations.

Evaluate imagery availability and export permissions before committing to a map provider.

If internet access is unavailable, geographic editing and file conversion should remain usable wherever possible.

## 7. Object Explorer

Provide an object explorer inspired by Google Earth Pro's Places panel, but with substantially improved selection and organization capabilities.

### 7.1. Object hierarchy

Support:

- Imported files.
- Layers.
- Folders.
- Groups.
- Individual objects.

### 7.2. Object management

Allow users to:

- Rename objects and folders.
- Create and organize groups.
- Drag and drop objects between folders.
- Group and ungroup objects.
- Duplicate objects.
- Delete objects.
- Show and hide objects.
- Lock and unlock objects.
- Isolate selected objects.
- Hide unselected objects.
- Expand and collapse folders.
- Search and filter objects.
- Inspect object counts.

Support batch operations wherever appropriate.

### 7.3. Selection synchronization

Selection must be synchronized between the object explorer and the map.

Selecting an object in either location should highlight it in both.

Provide optional hover highlighting.

Hidden and locked objects should be excluded from normal map selection and editing.

Clearly distinguish selected, hidden, locked, and isolated objects.

## 8. Advanced Selection Tools

Implement intuitive selection mechanics inspired by AutoCAD.

Support:

- Single selection.
- Ctrl-based multi-selection.
- Shift-based range selection in the object explorer.
- Window selection.
- Crossing selection.
- Select all.
- Deselect all.
- Invert selection.
- Select similar.
- Select by layer.
- Select by color.
- Select by geometry type.
- Select by imported file.
- Select connected geometry.

Allow users to add or remove objects from an existing selection without restarting the selection process.

When objects overlap, provide a convenient selection cycling mechanism.

Make common selection actions accessible through right-click menus and keyboard shortcuts.

Select Similar should provide sensible default matching behavior and allow users to choose which properties determine similarity.

Do not require users to open complicated filtering dialogs for common selection operations.

## 9. Live Alignment and Geometry Manipulation

This is one of the application's primary features.

A major problem this application must solve is the repetitive conversion cycle caused by geographic misalignment.

Users should not need to repeatedly convert DWG to KMZ, inspect the result in Google Earth Pro, return to another application, adjust the drawing, and convert again.

Instead, the entire correction process must occur within one workspace.

Allow users to import multiple CAD and geographic files, display them simultaneously, and physically reposition their geometry against satellite imagery or other imported reference objects.

Physical geometry manipulation must be intuitive and immediately visible.

### 9.1. Transformation scope

Allow transformations at the following levels:

- Entire imported file.
- Layer.
- Folder.
- Group.
- Individual object.
- Multiple selected objects.
- Individual vertices.

Preserve relative positions when transforming multiple selected objects.

### 9.2. Move

Support:

- Free dragging directly on the map.
- Base-point-to-destination movement.
- Numerical X and Y offsets.
- Movement to a specified geographic coordinate.
- Keyboard nudging.
- Adjustable nudge increments.

Moving geometry should be as intuitive as dragging objects in a graphical editor.

Users must be able to physically move geometry without modifying coordinate system settings.

### 9.3. Rotate

Support:

- Interactive rotation.
- Exact numerical rotation angles.
- User-defined rotation pivots.
- Rotation around the selection center.
- Alignment against a reference segment or direction.

### 9.4. Scale

Support:

- Uniform scaling.
- Exact scale factor input.
- User-defined scaling pivots.
- Scaling using a known reference distance.

Scaling must be deliberate and clearly communicated because it changes actual geometry dimensions.

Do not introduce accidental scaling during ordinary movement or alignment.

### 9.5. Reference alignment

Support:

- One-point alignment for translation.
- Two-point alignment for translation and rotation.
- Optional uniform scaling during two-point alignment.
- Alignment between imported drawings.
- Alignment against known geographic coordinates.

Allow reference objects to be locked while other geometry is adjusted.

### 9.6. Snapping

Provide practical snapping modes:

- Endpoint.
- Vertex.
- Midpoint.
- Intersection.
- Nearest geometry.

Allow snapping to be enabled or disabled quickly.

Provide adjustable snapping tolerance.

Display clear visual indicators when snapping is active.

### 9.7. Transformation feedback

- Show geometry moving in real time.
- Display relevant transformation values.
- Preview changes before committing when appropriate.
- Allow confirmation or cancellation.
- Support undo and redo.

Perform precision-sensitive transformations in an appropriate projected coordinate system rather than treating latitude and longitude as ordinary Cartesian coordinates.

## 10. Coordinate System Correction vs. Geometry Transformation

Clearly distinguish the following operations internally and within the interface:

- Assign coordinate system: Identify the coordinate system of existing source coordinates.
- Reproject: Convert coordinate representation while preserving geographic location.
- Move: Physically change geographic position.
- Rotate: Physically change geometry orientation.
- Scale: Physically change geometry dimensions.

Users must be able to perform coordinate system corrections and physical geometry adjustments without repeatedly exporting or reimporting files.

Maintain a clear and consistent relationship between source coordinates, coordinate system assignments, and subsequent transformations.

Changing a coordinate system after manual alignment must not silently discard or incorrectly duplicate previous transformations.

Communicate the consequences and allow users to preview the result.

When exporting, incorporate the final adjusted geographic positions into the destination coordinate system.

## 11. Vertex and Basic Geometry Editing

Provide a dedicated vertex editing mode similar to Google Earth Pro, but more intuitive and efficient.

Allow users to:

- Select individual vertices.
- Select multiple vertices.
- Move vertices.
- Add vertices along existing segments.
- Remove vertices.
- Enter exact vertex coordinates.
- Snap vertices to nearby geometry.
- Close open boundaries.
- Join connected line segments.
- Split geometry where necessary.

Allow basic creation of:

- Points.
- Lines.
- Polylines.
- Polygons.
- Rectangles.

These tools are primarily for reference creation, alignment, and minor corrections.

Do not expand this into a full CAD drafting environment.

Warn users about invalid geometry created during editing.

Do not silently repair or modify boundaries.

## 12. Original Geometry Preservation and Edit History

Always preserve the original imported geometry.

Provide:

- Undo and redo.
- Reset selected objects to their original positions.
- Reset entire imported drawings.
- Toggle original geometry visibility.
- Compare original and modified geometry.
- Display original geometry using faded or dashed outlines.
- Inspect relevant transformation information.

Never automatically overwrite original source files.

Users should be able to experiment with different alignments without permanently damaging source data.

Clearly distinguish visual alignment from verified survey-grade georeferencing.

Satellite imagery must not be treated as an authoritative survey reference.

## 13. Contextual Properties and Inspection

Provide a compact, contextual properties panel.

Display applicable information such as:

- Object name.
- Source file.
- Layer or folder.
- Geometry type.
- Coordinate system.
- Coordinates.
- Color.
- Fill color.
- Opacity.
- Line width.
- Vertex count.
- Length.
- Perimeter.
- Area in square meters and hectares.
- Elevation, where available.

Allow batch editing of applicable properties.

Update measurements automatically after geometry modifications.

Distinguish original measurements from modified measurements where relevant.

Use appropriate projected or geodesic calculations for geographic measurements.

The purpose is convenient inspection and alignment verification, not advanced surveying computations.

## 14. Export and Conversion Management

Allow users to export:

- All objects.
- Selected objects.
- Visible objects.
- Specific imported files.
- Specific layers, folders, or groups.

### 14.1. Export settings

Provide relevant options for:

- Output format.
- Destination coordinate system.
- Drawing units.
- Layer and folder preservation.
- Object naming.
- Color and style preservation.
- Polygon fill.
- Elevation handling.
- Curve approximation.

For KML and KMZ, ensure correct WGS84 geographic coordinates and Google Earth Pro compatibility.

For DWG and DXF, ensure correct destination coordinates, drawing units, and CAD compatibility.

Preserve the final adjusted geometry.

### 14.2. Export convenience

- Remember the last-used export settings.
- Default the output directory to the relevant source file's directory.
- Suggest sensible filenames.
- Ask before overwriting existing files.
- Allow users to open exported files immediately.
- Allow users to open the containing folder.
- Allow KML and KMZ files to be opened directly in Google Earth Pro.

Provide a quick export option using previously confirmed settings.

### 14.3. Conversion summary

Provide a concise summary showing:

- Exported object count.
- Coordinate system used.
- Output format.
- Unsupported or omitted entities.
- Relevant warnings.
- Output file location.

Support batch conversion using confirmed coordinate system settings.

Do not silently guess coordinate systems during unattended batch conversion.

## 15. Integrated Vicinity Map Creator

Include a dedicated vicinity map creation mode that reuses the application's existing geographic map, imported geometry, and rendering capabilities.

The output must be a complete, professionally composed vicinity map sheet, not merely a cropped satellite screenshot.

This feature must remain general-purpose and must not assume the subject is a property or land parcel.

The vicinity map creator should make it possible to produce a presentable map in a few steps without requiring another graphics or presentation application.

### 15.1. Capture mode

Allow users to activate a rectangular capture frame directly on the map.

The frame should:

- Maintain a fixed aspect ratio based on the selected map frame dimensions.
- Be freely repositionable.
- Be proportionally resizable.
- Allow the underlying map to be panned and zoomed.
- Dim the area outside the selected coverage.
- Clearly preview the geographic area being captured.

Allow automatic centering around selected geometry.

Capture visible or selected geographic objects together with the chosen map background.

After confirming the coverage, open the vicinity map composition editor.

Do not flatten all captured elements into a single image prematurely.

Retain geographic coverage, geometry, styles, and annotations as independently editable elements wherever possible.

### 15.2. Fixed output dimensions

Support fixed-resolution presets, including:

- 1085 × 740 pixels.
- 1920 × 1080 pixels.
- 1080 × 1350 pixels.
- 1080 × 1080 pixels.
- A4.
- A3.
- Letter.
- Custom dimensions.

Support portrait and landscape orientations where appropriate.

For physical paper sizes, provide appropriate print resolution settings.

Remember the last-used dimensions.

The selected output dimensions apply to the complete vicinity map sheet, including the map, side panel, and other layout elements.

The geographic coverage may change, but the final output dimensions must remain consistent.

### 15.3. Default side-panel layout

Use a professional side-panel composition as the default vicinity map layout.

The main geographic map should occupy the majority of the sheet, with a dedicated information panel beside it.

The exact visual design should be polished, balanced, and professionally composed.

Do not rigidly follow a generic information-card layout.

The finished output should resemble a professionally prepared cartographic vicinity map.

Allow users to adjust:

- Main map frame size.
- Side panel width.
- Side panel position.
- Margins.
- Borders.
- Spacing.
- Background colors.
- Typography.
- Information arrangement.

Provide professionally designed default templates so users do not need to start from an empty canvas.

Allow other layout arrangements when appropriate, but prioritize the side-panel layout.

### 15.4. Configurable information panel

Support optional, editable components such as:

- Map title.
- Project or subject name.
- Geographic location.
- Custom information fields.
- Descriptions.
- Notes.
- Legend.
- Regional locator map.
- Coordinates.
- Organization name.
- Prepared-by information.
- Date.
- Company or organization logo.
- Supporting images.
- Map and data source attribution.

Allow information fields to be added, renamed, reordered, edited, or removed.

Do not hardcode property-specific information.

Automatically populate relevant information from selected geometry when possible, but allow manual overrides.

Do not invent missing project information.

Users should be able to create templates for different organizations, industries, and purposes.

### 15.5. Main map composition

Keep the following elements independently editable:

- Map background.
- Imported geometry.
- Labels.
- Annotations.
- Markers.
- Route lines.
- Map decorations.
- Information panel components.

Allow users to:

- Pan and zoom the background map within its frame.
- Change the map background type.
- Show and hide geographic objects.
- Restyle imported geometry.
- Highlight selected objects.
- Adjust outline colors, widths, fills, and opacity.
- Add text labels.
- Add arrows and leader lines.
- Add location markers.
- Add simple shapes.
- Add reference and route lines.
- Move, resize, rotate, duplicate, and delete annotations.

The map background must always fill its assigned frame without exposing blank canvas areas.

If imagery is unavailable, clearly communicate the missing coverage rather than fabricating map content.

Geographically anchored objects must remain correctly positioned when the map is panned or zoomed.

Distinguish geographically anchored annotations from ordinary layout elements.

Presentation-only edits must not modify the underlying geographic or CAD geometry.

### 15.6. Cartographic elements

Support:

- Automatically oriented north arrow.
- Automatically calculated scale bar.
- Configurable legend.
- Optional regional locator or inset map.
- Coordinate labels where appropriate.
- Map border.
- Required source attribution.

North arrows and scale bars must update when map orientation or scale changes.

Allow the main map and inset map to have independent geographic coverage, zoom levels, and map styles.

### 15.7. Layout editing convenience

Provide lightweight composition editing tools:

- Alignment guides.
- Snapping to frame edges.
- Snapping between elements.
- Element ordering.
- Bring forward and send backward.
- Duplicate elements.
- Lock elements.
- Undo and redo.
- Reusable layout templates.
- Reusable visual style presets.

Allow users to save a customized vicinity map template and reuse it with different geographic data.

Remember commonly used settings.

Do not turn the composition editor into a full graphic design application.

### 15.8. Vicinity map export

Support:

- PNG.
- JPEG.
- PDF.
- Direct clipboard copying.

Export at the exact selected dimensions or physical page size.

Support optional higher-resolution rendering where the available imagery permits it.

Do not imply that upscaling increases the original imagery's geographic detail.

Exclude editing guides, selection handles, application controls, and other interface elements from exported maps.

Preserve required map attribution.

Allow users to export immediately using a default template or open the composition editor for further customization.

## 16. Workspace Management

Allow users to save and reopen editable workspaces.

A saved workspace should retain:

- Imported geometry.
- Source file information.
- Object hierarchy.
- Coordinate system assignments.
- Geometry transformations.
- Visibility states.
- Locked objects.
- Visual settings.
- Map position.
- Relevant editing state.
- Vicinity map compositions.

Use a lightweight local project format.

Avoid unnecessary database infrastructure.

Provide autosave and basic crash recovery.

Clearly communicate missing external resources when reopening a workspace.

Do not require an online account or cloud storage.

## 17. Quality-of-Life Features

Include practical improvements that reduce repetitive work:

- Drag-and-drop file importing.
- Multiple file importing.
- Recent files and workspaces.
- Persistent application settings.
- Projection presets.
- Export presets.
- Vicinity map templates.
- Keyboard shortcuts.
- Familiar CAD-style command aliases where useful.
- Right-click context menus.
- Selection cycling.
- Layer isolation.
- Copy and paste coordinates.
- Quick coordinate navigation.
- Adjustable snapping.
- Keyboard nudging.
- Batch conversion.
- Quick export.
- Undo and redo.
- Progress indicators.
- Cancelable long-running operations.
- Helpful error recovery.

Frequently used operations should require as few clicks as reasonably possible.

Avoid unnecessary configuration dialogs.

Do not make users repeatedly enter information the application already knows.

## 18. Performance and Lightweight Architecture

Target Windows 10 and Windows 11.

The application must be suitable for everyday use on ordinary office computers.

Prioritize:

- Fast startup.
- Low idle resource consumption.
- Responsive map interaction.
- Smooth geometry manipulation.
- Efficient rendering.
- Efficient object selection.
- Minimal unnecessary dependencies.
- Reasonable installation size.
- Reliable local file processing.

Use background processing for expensive operations so the interface remains responsive.

Use appropriate spatial indexing and rendering optimizations when necessary.

Avoid introducing complex infrastructure prematurely.

The application should:

- Operate without mandatory account registration.
- Operate without mandatory subscriptions.
- Operate without unnecessary backend servers.
- Support offline conversion and geometry editing wherever possible.
- Require internet access only for features that genuinely need it, such as online imagery and location search.

Normal operation should not require AutoCAD or Google Earth Pro to be running.

If an external DWG conversion dependency is unavoidable, clearly identify it and minimize the inconvenience to the user.

Prefer a straightforward installation and launch process.

The completed application should eventually be distributable as a normal Windows desktop application.

## 19. Accuracy, Reliability, and Data Safety

- Preserve double-precision coordinate calculations.
- Use verified coordinate reference system definitions.
- Apply appropriate datum transformations.
- Preserve original geometry and source units.
- Validate coordinate transformations.
- Detect invalid and suspicious geographic placement.
- Detect basic invalid geometry.
- Prevent accidental source file modification.
- Warn users before destructive or dimension-changing operations.
- Provide reliable undo and redo.
- Preserve user work when operations fail.
- Clearly report conversion limitations.
- Distinguish visual alignment from verified geographic accuracy.

Do not silently alter geometry, guess uncertain coordinate systems, or discard unsupported information.

Do not misrepresent approximate transformations as survey-grade results.

## 20. Technical and Licensing Considerations

Evaluate suitable technologies before selecting the architecture.

Potential technologies may include:

- PySide6 or another suitable desktop UI framework.
- PyProj or PROJ.
- GDAL.
- ezdxf.
- Shapely or equivalent geometry libraries.
- OpenLayers, MapLibre, or another suitable map renderer.
- Appropriate DWG reading and writing libraries or conversion utilities.

These are suggestions, not mandatory dependencies.

Select technologies based on:

- Performance.
- Reliability.
- Maintainability.
- Installation size.
- Licensing.
- Redistribution rights.
- Windows compatibility.
- Development complexity.
- Operating cost.
- Suitability for a polished user interface.

Pay particular attention to:

- DWG format support and redistribution restrictions.
- Satellite imagery access and image export permissions.
- Coordinate transformation accuracy.
- Offline functionality.
- Compatibility with AutoCAD 2021 and Google Earth Pro.

Do not introduce paid services or dependencies without clearly identifying their costs and obtaining approval where necessary.

Do not promise capabilities that the selected dependencies cannot reliably provide.

If a requirement cannot be implemented as specified, explain the limitation and propose the closest practical alternative.

Do not silently remove the requirement.

## 21. Scope Boundaries

This application must remain focused on:

- File conversion.
- Geographic visualization.
- Coordinate system correction.
- Geometry alignment.
- Basic geometry editing.
- Object management.
- Vicinity map creation.

Do not implement unnecessary features such as:

- Full CAD drafting systems.
- Advanced surveying computation engines.
- Advanced GIS spatial analysis.
- 3D modeling.
- Terrain analysis.
- Raster processing suites.
- Cloud collaboration.
- Enterprise database systems.
- Plugin marketplaces.
- AI features without a demonstrated practical benefit.
- Real estate management systems.
- Industry-specific project management systems.

The application should remain data-agnostic.

Use general terminology such as objects, geometry, boundaries, layers, projects, and subjects rather than assuming all imported data represents properties.

## 22. Development Strategy

Do not attempt to implement the entire application in one uncontrolled development cycle.

Divide development into manageable, independently testable phases.

Suggested phases:

1. Technical validation and architecture.
2. Application foundation and UI design system.
3. File import, export, and coordinate transformations.
4. Interactive geographic map and projection detection.
5. Object explorer and selection tools.
6. Live alignment and geometry transformations.
7. Vertex editing and contextual properties.
8. Workspace management and batch conversion.
9. Vicinity map capture and composition editor.
10. Performance optimization, usability testing, and packaging.

These phases are organizational guidelines, not a requirement to complete every preceding phase before creating a usable initial build.

Establish a functional end-to-end conversion workflow early.

Create an initial vertical slice of the three primary application modules:

- Converter.
- Alignment editor.
- Vicinity map creator.

Progressively improve functionality without compromising existing working features.

Treat UI and UX as part of every development phase, not a final cosmetic task.

Keep the codebase modular and maintainable.

Reuse components between the main workspace and vicinity map editor wherever practical.

Avoid unnecessary architectural abstractions.

## 23. Testing and Acceptance Criteria

Test using representative Philippine CAD and geographic files.

Include scenarios involving:

- Correctly georeferenced DWG files.
- Ambiguous coordinate systems.
- Incorrect coordinate systems.
- Local survey coordinates.
- Geometry outside Philippine bounds.
- Multiple imported files using different coordinate systems.
- Misaligned drawings.
- Manual geometry transformations.
- Vertex modifications.
- Unsupported CAD entities.
- Bidirectional file conversion.
- Large object selections.
- Workspace saving and reopening.
- Vicinity map generation.
- Exact output dimensions.

Validate coordinate transformations using known reference points.

Test exported files in AutoCAD and Google Earth Pro when those applications are available.

Evaluate geometry preservation and round-trip conversion accuracy within the limitations of each format.

Use representative synthetic test fixtures where actual user files are unavailable.

Clearly distinguish automated validation from real-world application compatibility testing.

Do not claim tests were performed if they were not.

### 23.1. Usability acceptance criteria

A feature is not considered complete merely because it functions technically.

It must also be:

- Easy to discover.
- Easy to understand.
- Responsive.
- Consistent with other application features.
- Clearly communicated.
- Convenient to operate.
- Recoverable when mistakes occur.

Review common workflows for:

- Unnecessary clicks.
- Confusing terminology.
- Excessive dialogs.
- Inconsistent behavior.
- Unclear feedback.
- Visual clutter.
- Unnecessary manual configuration.

Do not consider a technically functional but inconvenient interface acceptable.

### 23.2. Performance acceptance criteria

Establish measurable performance targets appropriate to the selected architecture and available test hardware.

Measure relevant characteristics such as:

- Startup time.
- Idle memory consumption.
- Import and export processing time.
- Map interaction responsiveness.
- Selection responsiveness.
- Transformation responsiveness.

Do not invent benchmark results.

Optimize demonstrated bottlenecks rather than introducing speculative complexity.

## 24. Expected User Workflows

### Simple conversion

Import DWG → Confirm coordinate system → Preview geographic placement → Export KMZ.

### Reverse conversion

Import KMZ → Select required objects → Choose destination coordinate system → Export DWG.

### Misaligned drawings

Import multiple drawings → Inspect geographic placement → Lock reference geometry → Select misaligned geometry → Move, rotate, or adjust directly on the map → Export final result.

### Unknown local coordinates

Import drawing → Locate intended geographic area → Place drawing manually → Align against reference points → Export.

### Multiple-object editing

Import file → Select similar objects → Apply a shared transformation or style → Export selected objects.

### Vicinity map creation

Import or select geographic objects → Activate capture mode → Position fixed-ratio frame → Confirm coverage → Open professional side-panel template → Edit map and information components → Export completed vicinity map sheet.

All workflows should minimize software switching, repetitive conversion, and unnecessary manual configuration.

## 25. Initial Implementation — BEGIN IMMEDIATELY

Begin implementation immediately.

Do not limit the initial session to planning, architectural documentation, feasibility reports, or static UI mockups.

Perform the necessary technical assessment, select a suitable lightweight architecture, and proceed with building a functional initial version.

Do not wait for approval of an extensive development roadmap before beginning implementation.

Make reasonable technical decisions independently.

Request clarification only when a genuine blocker materially affects accuracy, licensing, cost, essential functionality, or data safety.

### 25.1. Initial build objectives

The initial build should establish:

- A polished, usable desktop interface.
- A consistent visual design system.
- An interactive geographic map.
- Working CAD and geographic file import and export.
- Coordinate system selection.
- Geographic placement preview.
- A functional object explorer.
- Basic object selection and multi-selection.
- Interactive geometry movement.
- Basic rotation and scaling.
- Undo and redo.
- A basic vicinity map capture workflow.
- A professional default side-panel composition.
- Working vicinity map image export.

Prioritize establishing all three primary application modules in a usable form.

The initial version does not need to implement every requirement in this specification.

However, it should provide a genuine functional foundation that can be personally tested and evaluated.

### 25.2. Initial implementation priorities

Prioritize the following in order:

1. Validate the essential file conversion and coordinate transformation capabilities.
2. Establish a functional and polished desktop workspace.
3. Connect imported geometry to the interactive geographic map.
4. Enable basic object management and selection.
5. Enable physical geometry alignment and transformations.
6. Establish a basic vicinity map capture and composition workflow.
7. Verify the implemented workflows.
8. Document limitations and remaining requirements.

Do not spend the entire initial implementation session creating an attractive interface without validating the underlying conversion and geographic functionality.

Likewise, do not deliver a technically functional conversion engine with an inconvenient or unusable interface.

### 25.3. Implementation integrity

Prioritize complete, working workflows over partially implemented features.

Do not use:

- Nonfunctional buttons.
- Simulated conversions.
- Fabricated map data.
- Fake processing indicators.
- Placeholder functionality presented as complete.
- Hardcoded results that only work with demonstration data.

If a feature cannot be implemented yet, clearly identify it as unavailable or deferred.

If native DWG support is blocked by licensing or dependency availability, establish a genuine DXF-based conversion workflow while documenting the exact DWG blocker and practical integration options.

Do not misrepresent DXF support as DWG support.

If satellite imagery access is blocked, use a legally accessible alternative and clearly document the limitation.

Do not allow a single blocked dependency to prevent progress on unrelated functional modules.

### 25.4. Initial build completion requirements

At the end of the initial implementation:

- Provide a runnable application.
- Provide clear launch instructions.
- Provide dependency installation instructions where necessary.
- Explain what has been implemented.
- Identify incomplete features.
- Identify known limitations.
- Report actual test results.
- Document important technical decisions.
- Recommend the next development priorities.

If the development environment cannot launch or test the graphical application, provide the runnable implementation and clearly identify which checks require testing on the target Windows machine.

Do not claim the application is production-ready.

The goal of the initial session is to produce a functional foundation that the user can personally test and evaluate.

## 26. Persistent Project Documentation and Usage Efficiency

Maintain concise project documentation inside the repository.

### SPEC.md

Store this complete master specification as the authoritative long-term product requirements.

Do not repeatedly rewrite the specification unless the user requests changes.

### PROGRESS.md

Maintain an up-to-date development progress file containing:

- Completed features.
- Partially implemented features.
- Remaining requirements.
- Known issues.
- Current technical blockers.
- Important technical decisions.
- Relevant dependency information.
- Latest test results.
- Recommended next steps.

Keep this file concise and useful for continuing development in subsequent sessions.

### README.md

Provide:

- Application overview.
- Installation instructions.
- Launch instructions.
- Basic usage instructions.
- Known limitations.
- Required external dependencies.

### Development efficiency requirements

- Avoid unnecessary repeated analysis of completed work.
- Consult existing project documentation before making changes.
- Do not repeatedly regenerate unchanged code.
- Avoid rewriting working modules without a demonstrated reason.
- Make targeted modifications.
- Reuse existing components.
- Avoid unnecessary dependency installations.
- Keep implementation reports concise.
- Prioritize working software over excessive documentation.
- Do not perform unrelated refactoring.
- Do not expand the scope without a demonstrated practical benefit.

When continuing development in subsequent sessions, use SPEC.md and PROGRESS.md to understand the current state and remaining requirements.

## 27. Version Control and Incremental Commits

You are authorized to commit and push changes incrementally throughout development without requesting approval for each commit or push.

Do not wait until the entire application or development session is complete before committing changes.

### Commit strategy

- Commit after completing meaningful, functional milestones.
- Keep commits focused and logically organized.
- Use clear, descriptive commit messages.
- Test affected functionality before committing whenever practical.
- Avoid excessively granular commits for trivial changes.
- Avoid combining unrelated changes into unnecessarily large commits.
- Update PROGRESS.md at meaningful development checkpoints.

### Push strategy

- Push completed milestones to the configured remote repository.
- Push periodically to preserve development progress.
- Follow the repository's existing branch conventions.
- Do not force-push or rewrite existing history without explicit approval.
- Do not overwrite unrelated user changes.
- Never commit credentials, API keys, sensitive data, or unnecessary generated files.

### Development continuity

Use Git history as a reliable record of development progress.

Maintain recoverable checkpoints so unsuccessful implementations can be reverted without sacrificing previously working functionality.

If a commit or push fails, report the issue and continue local development where possible.

Do not interrupt development merely to request permission for routine commits and pushes.

Prioritize meaningful progress over excessive version control activity.

## FINAL GUIDING PRINCIPLE

Build a complete, polished, lightweight professional utility that makes geographic file conversion, alignment, editing, and vicinity map creation significantly easier.

Do not overengineer it.

Do not oversimplify it.

Do not sacrifice usability for technical convenience.

Do not confuse feature quantity with usefulness.

Do not confuse technical functionality with usability.

The application exists to make the user's life easier.

**The software should absorb complexity, not transfer it to the user.**

Begin implementation now.