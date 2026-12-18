# freecad-slic3r-tools
Tools for running Slic3r from FreeCAD

* [Installation](https://github.com/limikael/freecad-slic3r-tools/#installation)
* [Compatibility](https://github.com/limikael/freecad-slic3r-tools/#compatibility)
* [Settings](https://github.com/limikael/freecad-slic3r-tools/#settings)
* [Tools](https://github.com/limikael/freecad-slic3r-tools/#tools)
* [Feedback](https://github.com/limikael/freecad-slic3r-tools/#feedback)

This module lets you quickly export all visible parts in the current document, and open the resulting .stl file in Slic3r.
You can also set up a default print profile, and directly get information about the resources that would be used to print it,
as well as quickly generate the .gcode file.

## Installation

This module is in the add-on manager. Just go to Tools >> Addon manager to install it.

## Compatibility

This module has been tested with FreeCAD 0.18 and Slic3r Prusa Edition 1.41.3 on Linux. It shouldn't need any external dependencies, and shold work fine other versions of Slic3r on other operating systems as well, but I haven't had a chance to test them so far. I don't think it will work with earlier versions of FreeCAD, however, since this module requires Python 3.

If you have a chance to test the module on other operating systems and with other versions of Slic3r, please let me know!

## Settings

Before you can use the module there are a few settings you need to set. To access these settings, go to "Edit >> Preferences" and then select "Slic3r Tools". The settings are:

### Path to slic3r executable

Set up the path to your where your slic3r executable is on your hard drive. If you run windows, this is the .exe file. If you run Linux, you can point to the .AppImage file here.

### Path to slic3r profile .ini file

This should point to a slic3r .ini file. The .ini file contains information about which printer you are using as well as layer
height, etc. While Slic3r has a GUI to let you work with several profiles at once and quickly change between them, the SLic3r
Toolbar can only work with one profile. To export the current profile from slic3r and use it from Slic3r Toolbar, go to
"File >> Export Config..." from inside Slic3r.

### Destination directory for .stl files

By default, slic3r-tools will export .stl files to the same direcotry as the main free cad document. If you want to
export .stl files somewhere lese, you can set a directory here.

## Tools
<img align="right" width="50" src="https://raw.githubusercontent.com/limikael/freecad-slic3r-tools/master/Resources/icons/Stl.svg?sanitize=true">

### Export visible as .stl
This command exports the current document as a .stl file. It works in a similar way as choosing "File... >> Export..." in
the menu. However, while the default export option requires you to first select which objects you want to export, this
option exports all visible object. There is no prompt to ask for a file name, the name of the exported .stl file will be derived from your document file name.

### Export each Body as .stl
Makes all `PartDesign::Body` (or `Part::Feature` fallback) solids visible, automatically orients each part for FDM 3D printing (maximizing flat bed-contact surface area while minimizing downward overhangs and center-of-mass height), centers each part at `X=0, Y=0, Z=0`, and exports each Body as its own `<BodyLabel>.stl` file into a `STL/` subfolder next to your `.FCStd` document (or into your configured STL destination directory).

Works directly on your main parametric `.FCStd` document as well as on an unsaved `_PrintPlate` document created by **Arrange Bodies on Print Plate**.

### Arrange Bodies on Print Plate
Creates a new temporary `<DocName>_PrintPlate` document containing non-parametric copies of every `PartDesign::Body`, auto-oriented for FDM 3D printing and laid out flat on `Z=0` in a `10 mm`-spaced grid (`220 mm` max row width) without modifying placements in your original parametric assembly.

<img align="right" width="50" src="https://raw.githubusercontent.com/limikael/freecad-slic3r-tools/master/Resources/icons/Slic3r.svg?sanitize=true">

### Run Slic3r
Export the current document as .stl. Run slic3r and open the .stl file in Slic3r.

<img align="right" width="50" src="https://raw.githubusercontent.com/limikael/freecad-slic3r-tools/master/Resources/icons/Slic3rInfo.svg?sanitize=true">

### Show Slic3r Info
Show quick information for your print. The information includes estimated print time, used filament and filament cost. In order to use this command, you need to set a profile .ini file for slic3r to use, see above.

<img align="right" width="50" src="https://raw.githubusercontent.com/limikael/freecad-slic3r-tools/master/Resources/icons/Slic3rGcode.svg?sanitize=true">

### Run Slic3r
Export .gcode for the current document, with the current slic3r settings. In order to use this command, you need to set a profile .ini file for slic3r to use, see above. There is no prompt to ask for a file name, the name of the exported .gcode file will be derived from your document file name.

## Feedback
All types of feedback, suggestions and contributions are much welcome!

For discussion, you can use [this thread on the FreeCAD forum](https://forum.freecadweb.org/viewtopic.php?f=9&t=36342). 

## Support & Donations

- **Ko-fi:** [https://ko-fi.com/dotslashsuperstar](https://ko-fi.com/dotslashsuperstar)
- **Bitcoin (BTC):** `bc1qu0me8tyyz0slhuwgxf6dnj7hg98n9ea8nxlyrp`
