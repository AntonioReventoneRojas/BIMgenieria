# BIMgeniería - MEP engineering tools

![BIMgenieria ribbon](BIMgenieria.extension/Images_Readme/2024-11-11-Revit-1438.png)

BIMgeniería is my own [pyRevit](https://github.com/pyrevitlabs/pyRevit) extension to make BIM modelling, design and documentation of MEP projects (electrical, piping, ducts, conduits, cable trays and telecom) faster.

The project started in 2024 and is still in active development. New ideas are welcome. 💡

Most of the interface and docstrings are in English, but some tools (mainly Electrical) are still in Spanish. If you would like to help with translations, feel free to contact me on LinkedIn.

## Tools 🔧

The **BIMgenieria** ribbon tab is organized in the following panels. Many tools are under construction; please report any bug or issue you find.

- **Routing** – Creation and editing of MEP runs (conduits, cable trays, pipes and ducts): bends, offsets, kicks, connections, elevation matching and run selection.
- **Modify** – General editing tools: connect/disconnect elements, 3D rotation, smart align and distribute, workset matching and deletion of systems, families and parameters.
- **View** – View and model navigation: section boxes, crop regions, magic sections, 3D views from scope boxes and tools for Revit Links.
- **Electrical** – Electrical design and documentation: panel balance check, circuit tags, switch IDs, single-line diagram data and family parameters.
- **Quick Tools** – Day-to-day utilities: element info, exports (Excel, NWC), project cleanup, folder and view shortcuts, parameter copy, selection filters and copy from links.
- **Telecom** – Numbering of fire alarm and security devices.
- **Info** – Extension test button.

## Installation ⬇️

1. Download the repository as .zip.
2. Open CMD and run the following commands (adjust the path to the downloaded .zip):
   ```
   pyrevit extend ui BIMgenieria https://github.com/AntonioReventoneRojas/BIMgenieria --dest="%APPDATA%\pyRevit\extensions" --branch=main
   ```
3. Restart Revit, or reload pyRevit from its tab.

## Revit Versions ⌛

The tools were originally developed for Revit 2022. The shared `lib/revit/compat.py` handles API changes so the scripts can also run on newer versions (2024 – 2026). Scripts target **IronPython 2.7**.

## Credits 🙏

- Ing. Arq. Antonio Rojas – author and maintainer.
- Ing. Arq. Ivan Rodriguez - author.
- Ing. Arq. Isaac Manzano Nuñez - author.
- Smart Align: Gui Talarico (PyRevitPlus).
- pyRevitMEP-based tools: Cyril Waechter.
- Magic 3D View: original idea by Pangolin Tools, original version by Stéphane Rospars Dupin.
- Scope Box 3D View: M.Eng. Amir Moeini.

## Contributing 🫂

Contributions are always welcome! If you would like to help with development, feel free to contact me on LinkedIn.
