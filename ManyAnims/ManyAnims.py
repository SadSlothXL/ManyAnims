import maya.cmds as cmds
import os
import sys
import json

# Global variables
anim_path = None
export_path = None
normal_joints = []
ads_joints = []
default_namespace = ""  # sloth rig is iw4
selected_anim_files = []
export_cod4 = True
export_bo3 = False
# --- Add CAST LOGIC ---
export_cast = False
game_prefix = ""
export_selected_only = False
use_name_remap = False
export_layered_additive = False

# --- Save Settings ---
SETTINGS_FILE = os.path.join(os.getenv("APPDATA"),"ManyAnims","manyanims_settings.json")





#default settings
settings = {
    "export_cod4": True,
    "export_bo3": False,
    "default_namespace": "",
    "import_location": "",
    "export_location": "",
    "game_prefix": "",
    "use_name_remap": False,
    "export_layered_additive": False
}


def ensure_setting_dir():
    """ENSURE THE MANYANIMS FOLDER EXISTS"""
    settings_dir = os.path.dirname(SETTINGS_FILE)
    os.makedirs(settings_dir, exist_ok=True)


def load_settings():
    """Load settings from JSON file, or create defaults if missing."""
    global settings, export_cod4, export_bo3, default_namespace

    ensure_setting_dir()

    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                saved = json.load(f)
                settings.update(saved)
                for old_key in ("use_cast", "use_se_mode"):
                    settings.pop(old_key, None)
                print("[ManyAnims] Loaded settings:", settings)
        except Exception as e:
            print("[ManyAnims] Failed to load settings:", e)
    else:
        save_settings()  # Save defaults on first run

    # Apply loaded values to globals
    export_cod4 = settings.get("export_cod4", True)
    export_bo3 = settings.get("export_bo3", False)
    default_namespace = settings.get("default_namespace", "")
    import_location = settings.get("import_location", "")
    export_location = settings.get("export_location", "")
    game_prefix = settings.get("game_prefix", "")
    global use_name_remap

    use_name_remap = settings.get("use_name_remap", False)
    global export_layered_additive
    export_layered_additive = settings.get("export_layered_additive", False)

    # --- If the menu already exists, update checkboxes visually ---
    if cmds.menuItem("cod4ExportMenuItem", exists=True):
        cmds.menuItem("cod4ExportMenuItem", edit=True, checkBox=export_cod4)
    if cmds.menuItem("bo3ExportMenuItem", exists=True):
        cmds.menuItem("bo3ExportMenuItem", edit=True, checkBox=export_bo3)
    if cmds.menuItem("nameRemapMenuItem", exists=True):
        cmds.menuItem("nameRemapMenuItem", edit=True, checkBox=use_name_remap)
    if cmds.menuItem("layeredAdditiveMenuItem", exists=True):
        cmds.menuItem("layeredAdditiveMenuItem", edit=True, checkBox=export_layered_additive)


def save_settings():
    """Save current settings to JSON."""
    ensure_setting_dir()
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump(settings, f, indent=4)
        print("[ManyAnims] Saved settings:", settings)
    except Exception as e:
        print("[ManyAnims] Failed to save settings:", e)


# Plugin loading functions
def add_maya_scripts_to_sys_path():
    maya_script_paths = os.getenv('MAYA_SCRIPT_PATH')

    if maya_script_paths:
        paths = maya_script_paths.split(os.pathsep)
        for path in paths:
            if path not in sys.path:
                print(f"Adding {path} to sys.path")
                sys.path.append(path)
        return True
    else:
        print("MAYA_SCRIPT_PATH environment variable not found.")
        return False

# Initialize plugins
if add_maya_scripts_to_sys_path():
    try:
        import CoDMayaTools
        from CoDMayaTools import OBJECT_NAMES, CreateXModelWindow, GeneralWindow_ExportSelected
        print("Successfully imported CoDMayaTools")
    except ImportError as e:
        print(f"Error importing CoDMayaTools: {e}")
else:
    print("Could not add Maya scripts to sys.path")



def select_anim_files_dialog(*args):
    global anim_path, selected_anim_files

    file_filter = "*.cast"
    caption = "Select CAST Files to Export"

    # Start from saved import location if exists, otherwise project root
    start_dir = settings.get("import_location", "")
    if not start_dir or not os.path.exists(start_dir):
        start_dir = cmds.workspace(q=True, rd=True)

    selected = cmds.fileDialog2(fileMode=4, dialogStyle=2, caption=caption,
                                fileFilter=file_filter, startingDirectory=start_dir)

    if selected:
        selected_anim_files = selected
        anim_path = os.path.dirname(selected[0])

        print(f"[ManyAnims] Animation path set to: {anim_path}")
        print(f"[ManyAnims] Selected {len(selected_anim_files)} file(s)")
        cmds.confirmDialog(
            title="Animations Selected",
            message=f"Selected {len(selected_anim_files)} animation(s).",
            button=["OK"]
        )
        enable_ui_elements_if_paths_selected()
    else:
        selected_anim_files = []
        cmds.confirmDialog(title="No Selection", message="No animations selected.", button=["OK"])




def set_import_location(*args):
    selected = cmds.fileDialog2(fileMode=3, dialogStyle=2, caption="Select Default Import Folder")
    if selected:
        settings["import_location"] = selected[0]
        save_settings()
        cmds.confirmDialog(title="Import Location Set",
                           message=f"Default import folder set to:\n{selected[0]}", button=["OK"])

def set_export_location(*args):
    selected = cmds.fileDialog2(fileMode=3, dialogStyle=2, caption="Select Default Export Folder")
    if selected:
        settings["export_location"] = selected[0]
        save_settings()
        cmds.confirmDialog(title="Export Location Set",
                           message=f"Default export folder set to:\n{selected[0]}", button=["OK"])


def select_normal_joints(*args):
    selected_joints = cmds.ls(selection=True)
    if selected_joints:
        global normal_joints
        normal_joints = selected_joints
        trigger_export_if_all_selected()
    else:
        cmds.confirmDialog(title="Error", message="Please select joints for Normal animation.", button=["OK"])

def select_ads_joints(*args):
    selected_joints = cmds.ls(selection=True)
    if selected_joints:
        global ads_joints
        ads_joints = selected_joints
        trigger_export_if_all_selected()
    else:
        cmds.confirmDialog(title="Error", message="Please select joints for ADS animation.", button=["OK"])

def on_treyarch_checked(*args):
    if cmds.menuItem(treyarch_checkbox, query=True, checkBox=True):
        cmds.menuItem(iw_sh_checkbox, edit=True, checkBox=False)
        if anim_path and export_path:
            load_cast_from_path(anim_path)
        else:
            cmds.confirmDialog(title="Error", message="Please select both Anim Path and Export Path first.", button=["OK"])

def on_iw_sh_checked(*args):
    if cmds.menuItem(iw_sh_checkbox, query=True, checkBox=True):
        cmds.menuItem(treyarch_checkbox, edit=True, checkBox=False)
        if anim_path and export_path:
            load_cast_from_path(anim_path)
        else:
            cmds.confirmDialog(title="Error", message="Please select both Anim Path and Export Path first.", button=["OK"])

def toggle_cod4_export(*args):
    global export_cod4, export_bo3
    export_cod4 = True
    export_bo3 = False
    cmds.menuItem("cod4ExportMenuItem", edit=True, checkBox=export_cod4)
    cmds.menuItem("bo3ExportMenuItem", edit=True, checkBox=export_bo3)
    print(f"[ManyAnims] Export for CoD4: {export_cod4}")

    # Save setting
    settings["export_cod4"] = export_cod4
    settings["export_bo3"] = export_bo3
    save_settings()




    # Rest of existing logic...
    CoDMayaTools.SetCurrentGame("CoD4")
    auto_rename_state = CoDMayaTools.QueryToggableOption("AutomaticRename")
    if auto_rename_state:
        CoDMayaTools.SetToggableOption("AutomaticRename")
    cmds.evalDeferred("CoDMayaTools.CreateMenu()")


def toggle_export_selected_only(*args):
    global export_selected_only

    export_selected_only = not export_selected_only
    cmds.menuItem("exportSelectedMenuItem", edit=True, checkBox=export_selected_only)

    print(f"[ManyAnims] Export Selected Only Mode: {export_selected_only}")

    # -------------------------------------------------
    # AUTO TRIGGER EXPORT WHEN ENABLED
    # -------------------------------------------------
    if export_selected_only:

        if not anim_path or not export_path:
            cmds.confirmDialog(
                title="Error",
                message="Please select both Anim Path and Export Path first.",
                button=["OK"]
            )
            return

        current_selection = cmds.ls(selection=True)

        if not current_selection:
            cmds.confirmDialog(
                title="Error",
                message="No joints selected!",
                button=["OK"]
            )
            return

        print("[ManyAnims] Auto-triggering export using selected joints...")

        # Trigger export loop
        load_cast_from_path(anim_path)


def toggle_bo3_export(*args):
    global export_bo3, export_cod4
    export_bo3 = True
    export_cod4 = False
    cmds.menuItem("bo3ExportMenuItem", edit=True, checkBox=export_bo3)
    cmds.menuItem("cod4ExportMenuItem", edit=True, checkBox=export_cod4)
    print(f"[ManyAnims] Export for BO3: {export_bo3}")

    # Save setting
    settings["export_bo3"] = export_bo3
    settings["export_cod4"] = export_cod4
    save_settings()

    # Rest of existing logic...
    CoDMayaTools.SetCurrentGame("CoD12")
    auto_rename_state = CoDMayaTools.QueryToggableOption("AutomaticRename")
    if not auto_rename_state:
        CoDMayaTools.SetToggableOption("AutomaticRename")
    cmds.evalDeferred("CoDMayaTools.CreateMenu()")

def force_update_codmaya_menu_checkbox(item_name, desired_state):
    if cmds.menuItem(item_name, exists=True):
        cmds.menuItem(item_name, edit=True, checkBox=desired_state)

def create_progress_bar(numfiles):
    # Remove existing window if open
    if cmds.window("ManyAsserts_progress", exists=True):
        cmds.deleteUI("ManyAsserts_progress")

    # Create compact, borderless window
    window = cmds.window(
        "ManyAsserts_progress",
        title="Exporting Animations",
        sizeable=False,
        minimizeButton=False,
        maximizeButton=False,
        widthHeight=(320, 45)
    )

    # Use a formLayout to eliminate any internal padding
    form = cmds.formLayout()
    progress = cmds.progressBar("ManyAsserts_progress", maxValue=numfiles, height=20, width=300)

    # Attach progress bar to all sides (flush fit)
    cmds.formLayout(form, edit=True,
        attachForm=[(progress, 'top', 5), (progress, 'left', 10), (progress, 'right', 10), (progress, 'bottom', 5)]
    )

    cmds.showWindow(window)
    return progress


def update_progress_bar(progress_control, current_value):
    cmds.progressBar(progress_control, edit=True, progress=current_value)
    cmds.refresh()

def close_progress_bar():
    if cmds.control("ManyAsserts_progress", exists=True):
        cmds.deleteUI("ManyAsserts_progress")

def set_anim_path(*args):
    global anim_path
    selected = cmds.fileDialog2(fileMode=3, dialogStyle=2, caption="Select Animation Folder")
    if selected:
        anim_path = selected[0]
        cmds.confirmDialog(title="Anim Path Selected", message="Anim Path: " + anim_path, button=["OK"])
        enable_ui_elements_if_paths_selected()

def set_export_path(*args):
    global export_path
    start_dir = settings.get("export_location", "")
    if not start_dir or not os.path.exists(start_dir):
        start_dir = cmds.workspace(q=True, rd=True)

    selected = cmds.fileDialog2(fileMode=3, dialogStyle=2, caption="Select Export Folder",
                                startingDirectory=start_dir)

    if selected:
        export_path = selected[0]
        cmds.confirmDialog(title="Export Path Selected",
                           message=f"Export Path: {export_path}", button=["OK"])
        enable_ui_elements_if_paths_selected()


def enable_ui_elements_if_paths_selected():
    global anim_path, export_path
    if anim_path and export_path:
        toggle_ui_elements(True)

def toggle_ui_elements(enable):
    cmds.menuItem(treyarch_checkbox, edit=True, enable=enable)
    cmds.menuItem(iw_sh_checkbox, edit=True, enable=enable)
    cmds.menuItem(export_selected_menu_item, edit=True, enable=enable)
    #cmds.menuItem(select_normal_joints_button, edit=True, enable=enable)
    #cmds.menuItem(select_ads_joints_button, edit=True, enable=enable)

def trigger_export_if_all_selected():
    global export_selected_only

    # --- NEW MODE: Live Selection Only ---
    if export_selected_only:
        if anim_path and export_path:
            load_cast_from_path(anim_path)
        else:
            cmds.confirmDialog(title="Error",
                               message="Please select both Anim Path and Export Path first.",
                               button=["OK"])
        return

    # --- ORIGINAL BEHAVIOR ---
    if normal_joints and ads_joints:
        if anim_path and export_path:
            load_cast_from_path(anim_path)
        else:
            cmds.confirmDialog(title="Error",
                               message="Please select both Anim Path and Export Path first.",
                               button=["OK"])


def remap_anim_names(name):
    """Rename anim filenames."""
    name = name.replace("fast", "quick")
    name = name.replace("reload_intro", "reload_in")
    name = name.replace("first_pullout", "raise_first")
    name = name.replace("first_time_pullout", "raise_first")
    name = name.replace("first_raise", "raise_first")
    name = name.replace("pullout_first ", "raise_first")
    name = name.replace("lastshot", "fire_last")
    name = name.replace("last_shot", "fire_last")
    name = name.replace("lastfire", "fire_last")
    name = name.replace("ads_rechamber", "rechamber_ads")
    name = name.replace("ads_base_up", "ads_up")
    name = name.replace("ads_base_down", "ads_down")
    name = name.replace("viewmodel", "vm")
    name = name.replace("va_", "vm_")
    name = name.replace("ads_fire", "fire_ads")
    name = name.replace("putaway", "drop")
    name = name.replace("pullout", "raise")
    return name


original_save_reminder = CoDMayaTools.SaveReminder

def modified_save_reminder(allow_unsaved=True):
    return True

def show_about_dialog(*args):
    if cmds.window("manyanimsAboutWindow", exists=True):
        cmds.deleteUI("manyanimsAboutWindow")

    try:
        if cmds.windowPref("manyanimsAboutWindow", exists=True):
            cmds.windowPref("manyanimsAboutWindow", remove=True)
    except Exception:
        pass

    window = cmds.window(
        "manyanimsAboutWindow",
        title="About ManyAnims",
        sizeable=False,
        minimizeButton=False,
        maximizeButton=False
    )

    # Outer column with padding
    cmds.columnLayout(adjustableColumn=True, rowSpacing=0, columnOffset=("both", 20))

    cmds.separator(style="none", height=16)

    # Tool name (bold + large feel via boldLabelFont)
    cmds.text(label="ManyAnims Tool for Maya", font="boldLabelFont", align="center", height=22)
    cmds.separator(style="none", height=4)
    cmds.text(label="Batch Animation Exporter", font="smallPlainLabelFont", align="center", height=16)
    cmds.text(label="Created by elfenliedtopfan5 for Sloth", font="smallPlainLabelFont", align="center", height=16)

    cmds.separator(style="none", height=12)
    cmds.separator(style="in", height=1)
    cmds.separator(style="none", height=12)

    # Changelog header
    cmds.text(label="Changelog", font="boldLabelFont", align="left", height=18)
    cmds.separator(style="none", height=8)

    # Changelog entries — each as a two-part row: version tag + description
    changelog = [
        ("1.3.0", "Fixed BO3, BO4 and CW not exporting correct ads tags. Added anim auto rename and prefix option."),
        ("1.2.1", "Fixed set import and export location bug."),
        ("1.2.0", "Added set import/export location, fixed progress bar, added COD1 and COD2 rig converter support."),
        ("1.1.0", "Cast support and UI changes."),
        ("1.0.0", "Initial release."),
    ]

    for version, desc in changelog:
        cmds.rowLayout(numberOfColumns=2, columnWidth2=(60, 460), columnAlign2=("left", "left"), columnOffset2=(0, 8))
        cmds.text(label=f"v{version}", font="boldLabelFont", align="left")
        cmds.text(label=desc, font="smallPlainLabelFont", align="left", wordWrap=True)
        cmds.setParent("..")  # rowLayout
        cmds.separator(style="none", height=5)

    cmds.separator(style="none", height=12)
    cmds.separator(style="in", height=1)
    cmds.separator(style="none", height=10)

    # OK button centered
    cmds.rowLayout(numberOfColumns=3, adjustableColumn=2, columnWidth3=(180, 100, 180))
    cmds.separator(style="none")
    cmds.button(
        label="OK",
        height=28,
        command=lambda x: cmds.deleteUI("manyanimsAboutWindow")
    )
    cmds.separator(style="none")
    cmds.setParent("..")  # rowLayout

    cmds.separator(style="none", height=12)

    cmds.showWindow(window)
    cmds.window(window, edit=True, widthHeight=(560, 340))

def open_namespace_dialog(*args):
    global default_namespace
    result = cmds.promptDialog(
        title="Set Namespace",
        message="Enter Default Namespace:",
        button=["OK", "Cancel"],
        defaultButton="OK",
        cancelButton="Cancel",
        dismissString="Cancel",
        text=default_namespace
    )
    if result == "OK":
        default_namespace = cmds.promptDialog(query=True, text=True)
        print(f"[ManyAnims] Namespace set to: {default_namespace}")




# CAST SUPPORT ADD HERE ELFENLIEDTOPFAN5 19/09/2025 TAKEN FROM DERIVED FROM ALICE LOAD METHORD ON 01/09/25

def reset():
    try:
        import castplugin
        castplugin.utilityClearAnimation()
        print("[ManyAnims] Manual Reset Triggered")
    except Exception as e:
        print(f"[ManyAnims] Reset failed: {e}")

def toggle_name_remap(*args):
    global use_name_remap

    use_name_remap = not use_name_remap
    cmds.menuItem("nameRemapMenuItem", edit=True, checkBox=use_name_remap)

    settings["use_name_remap"] = use_name_remap
    save_settings()

    print(f"[ManyAnims] Filename Remapping Enabled: {use_name_remap}")


def toggle_layered_additive(*args):
    global export_layered_additive

    export_layered_additive = not export_layered_additive
    cmds.menuItem("layeredAdditiveMenuItem", edit=True, checkBox=export_layered_additive)

    settings["export_layered_additive"] = export_layered_additive
    save_settings()

    print(f"[ManyAnims] Export Layered Additives: {export_layered_additive}")


def most_recent_scene():
    """Most recent file from File > Recent Files (falls back to the open scene)."""
    recent = cmds.optionVar(q="RecentFilesList") if cmds.optionVar(exists="RecentFilesList") else []
    if isinstance(recent, str):
        recent = [recent]
    for path in reversed(recent or []):
        if path and os.path.exists(path):
            return path
    return cmds.file(q=True, sceneName=True) or None


def reload_scene(path):
    """Re-open the scene so the next layered additive starts from the saved base anim."""
    print(f"[ManyAnims] Layered additive → re-opening scene: {path}")
    cmds.file(path, open=True, force=True)



def set_game_prefix(*args):
    global game_prefix
    result = cmds.promptDialog(
        title="Set Game Prefix",
        message="Enter Game Prefix (e.g t6, iw3):",
        button=["OK", "Clear", "Cancel"],
        defaultButton="OK",
        cancelButton="Cancel",
        dismissString="Cancel",
        text=game_prefix
    )

    if result == "OK":
        game_prefix = cmds.promptDialog(query=True, text=True).strip().lower()
        settings["game_prefix"] = game_prefix
        save_settings()
        cmds.confirmDialog(title="Game Prefix Set", message=f"Game Prefix set to:\n{game_prefix}")
    elif result == "Clear":
        game_prefix = ""
        settings["game_prefix"] = ""
        save_settings()
        cmds.confirmDialog(title="Game Prefix Cleared", message="Game Prefix removed.")


def apply_game_prefix(name):
    """Insert game prefix after the first vm_ or va_ anywhere in the name."""
    if not game_prefix:
        return name

    # Replace the FIRST vm_ only
    if "vm_" in name:
        return name.replace("vm_", f"vm_{game_prefix}_", 1)

    # Replace the FIRST va_ only
    if "va_" in name:
        return name.replace("va_", f"va_{game_prefix}_", 1)

    return name



def hide_codmaya_progress_window():
    """Hide CoDMayaTools internal progress window if it appears."""
    try:
        for w in cmds.lsUI(type="window"):
            if "Progress" in w and ("CoDMayaTools" in w or "GeneralWindow" in w):
                cmds.deleteUI(w)
                print("[ManyAnims]  Suppressed CoDMayaTools internal progress bar:", w)
    except Exception as e:
        print(f"[ManyAnims]  Could not hide CoDMayaTools progress bar: {e}")
    


# --- Load CAST files ---
def load_cast_from_path(anim_path):
    try:
        import castplugin
    except ImportError:
        cmds.warning(" castplugin not found. Cannot import CAST files.")
        return

    # Collect all .cast files (or use selected)
    files_to_process = selected_anim_files or [
        os.path.join(anim_path, f) for f in os.listdir(anim_path) if f.lower().endswith(".cast")
    ]
    if not files_to_process:
        cmds.confirmDialog(title="No Animations", message="No .cast files to process.", button=["OK"])
        return

    # --- Layered additives: the scene is re-opened after every anim
    reload_path = None
    if export_layered_additive:
        reload_path = most_recent_scene()
        if not reload_path:
            cmds.confirmDialog(title="Error",
                               message="Export Layered Additives needs a saved scene to re-open.\n"
                                       "Save the scene with the base anim loaded first.",
                               button=["OK"])
            return
        if cmds.file(q=True, modified=True):
            answer = cmds.confirmDialog(title="Unsaved Changes",
                                        message=f"The scene is re-opened after every anim:\n{reload_path}\n\n"
                                                "Unsaved changes will be lost.",
                                        button=["Continue", "Cancel"],
                                        defaultButton="Cancel", cancelButton="Cancel",
                                        dismissString="Cancel")
            if answer != "Continue":
                return

    progress_control = create_progress_bar(len(files_to_process))

    # --- Cache original manual selection BEFORE CAST modifies it
    cached_manual_selection = cmds.ls(selection=True)

    for idx, cast_file_path in enumerate(files_to_process, 1):
        cast_file = os.path.basename(cast_file_path)

        # --- Layered additives: start every anim after the first from the re-opened scene
        if export_layered_additive and idx > 1:
            reload_scene(reload_path)

        print(f"[ManyAnims] Loading CAST animation: {cast_file_path}")

        # --- Clear animation keys (kept for layered additives, the base anim stays on the rig)
        joints = cmds.ls(type="joint")
        if joints and not export_layered_additive:
            cmds.cutKey(joints, time=(), option="keys")


        # --- Check for specific rig joint groups before clearing notetracks ---
        rig_joint_groups = {"tx:Joints", "iw2:Joints", "iw3:Joints"}
        scene_transforms = set(cmds.ls(type='transform'))

        # Look for any of the exact groups in the scene
        found_rig_groups = rig_joint_groups.intersection(scene_transforms)

        if found_rig_groups:
            print(f"[ManyAnims]  Found special rig joint group(s): {list(found_rig_groups)} → Skipping ClearAndRemoveCastNotetracks()")
        else:
            try:
                CoDMayaTools.ClearAndRemoveCastNotetracks("xanim")
                print("[ManyAnims]  Cleared and removed CAST notetracks.")
            except Exception as e:
                print(f"[ManyAnims]  Failed to clear CAST notetracks: {e}")
                
        castplugin.importCast(cast_file_path)

        # --- Determine export extension (.xanim_bin / .xanim_export)
        ext = ".xanim_export" if export_cod4 else ".xanim_bin"
        # --- CLEAN FILENAME (remap anim names) ---
        base = cast_file.replace(".cast", "")
        if use_name_remap:
            base = remap_anim_names(base)
        base = apply_game_prefix(base)

        output_file_path = os.path.join(export_path, base + ext)

        print(f"[ManyAnims] Remapped CAST output filename → {output_file_path}")

        print(f"[ManyAnims] Exporting to: {output_file_path}")

        # --- Refresh CoDMayaTools and prepare export
        CoDMayaTools.RefreshXAnimWindow()
        CoDMayaTools.SaveReminder = modified_save_reminder

        # Set export fields
        textFieldName = CoDMayaTools.OBJECT_NAMES['xanim'][0] + "_SaveToField"
        cmds.textField(textFieldName, edit=True, text=output_file_path)
        print(f"Exporting To: {textFieldName}")
        CoDMayaTools.SetFrames('xanim')
        fpsFieldName = CoDMayaTools.OBJECT_NAMES['xanim'][0] + "_FPSField"
        cmds.intField(fpsFieldName, edit=True, value=30)
        qualityField = CoDMayaTools.OBJECT_NAMES['xanim'][0] + "_qualityField"
        cmds.intField(qualityField, edit=True, value=0)

        # --- Determine method type
        #method_type = "treyarch" if cmds.menuItem(treyarch_checkbox, query=True, checkBox=True) else "iw/sh" 
        if export_selected_only:
            method_type = "manual"
        elif cmds.menuItem(treyarch_checkbox, query=True, checkBox=True):
            method_type = "treyarch"
        else:
            method_type = "iw/sh"
        fname = cast_file.lower() # have added in support for base as well 18/02/26
        is_ads = (
            "ads_up" in fname
            or "ads_down" in fname
            or "ads_base_up" in fname
            or "ads_base_down" in fname
        )

        # --- Layered additives (IW/SH): tag_ads1 becomes tag_ads for the export
        if export_layered_additive and method_type == "iw/sh":
            ads1 = f"{default_namespace}:tag_ads1"
            ads = f"{default_namespace}:tag_ads"
            if cmds.objExists(ads1):
                if cmds.objExists(ads):
                    cmds.rename(ads, f"{default_namespace}:tag_ads_base")
                cmds.rename(ads1, ads)
                print(f"[ManyAnims] Layered additive → renamed {ads1} to {ads}")
            else:
                print(f"[ManyAnims] Layered additive → {ads1} not found, exporting tag_ads as is")

        # --- Joint selection
        try:
            if method_type == "manual":

                current_selection = cached_manual_selection

                if not current_selection:
                    cmds.confirmDialog(
                        title="Error",
                        message="No joints selected for manual export!",
                        button=["OK"]
                    )
                    continue

                print(f"[ManyAnims] CAST Manual Mode → Using current selection: {current_selection}")
                cmds.select(clear=True)
                for j in current_selection:
                    if cmds.objExists(j):
                        cmds.select(j, add=True)

            elif method_type == "treyarch":

                if is_ads:
                    cmds.select(f"{default_namespace}:tag_view",
                                f"{default_namespace}:tag_torso")
                else:
                    cmds.select(f"{default_namespace}:tag_torso",
                                f"{default_namespace}:tag_cambone",
                                hierarchy=True)

            elif method_type == "iw/sh":

                if is_ads:
                    if cmds.objExists(f"{default_namespace}:tag_ads"):
                        cmds.select(f"{default_namespace}:tag_view",
                                    f"{default_namespace}:tag_ads")
                    else:
                        cmds.confirmDialog(
                            title="Error",
                            message=f"ADS joint ('{default_namespace}:tag_ads') not found!",
                            button=["OK"]
                        )
                        continue
                else:
                    if cmds.objExists(f"{default_namespace}:tag_ads") and cmds.objExists(f"{default_namespace}:tag_cambone"):
                        cmds.select(f"{default_namespace}:tag_ads",
                                    f"{default_namespace}:tag_cambone",
                                    hierarchy=True)
                    else:
                        cmds.confirmDialog(
                            title="Error",
                            message=f"Required joints not found in namespace '{default_namespace}'!",
                            button=["OK"]
                        )
                        continue

        except Exception as e:
            cmds.warning(f"[ManyAnims]  Failed to select joints for {cast_file}: {e}")
            continue

        # --- Read notetracks (only if CastNotetracks node exists in scene)
        has_cast_notetracks = cmds.objExists("CastNotetracks")
        if has_cast_notetracks:
            try:
                CoDMayaTools.ReadNotetracks('xanim')
                print("[ManyAnims] Read CAST notetracks.")
            except Exception as e:
                print(f"[ManyAnims]  Failed to read notetracks: {e}")

            # --- Clean notetracks (RemoveAudioOneShot calls RefreshXAnimWindow internally,
            #     which wipes the SaveToField — so we re-apply the path afterwards) ---
            try:
                CoDMayaTools.RemoveUnusableNotes('xanim')
                print("[ManyAnims] Removed unusable notetracks.")
            except Exception as e:
                print(f"[ManyAnims]  Failed to remove unusable notetracks: {e}")
            try:
                CoDMayaTools.RemoveAudioOneShot('xanim')
                print("[ManyAnims] Stripped AudioOneShot prefixes from notetracks.")
            except Exception as e:
                print(f"[ManyAnims]  Failed to strip AudioOneShot notetracks: {e}")

            # Re-apply export fields that RefreshXAnimWindow may have wiped
            cmds.textField(textFieldName, edit=True, text=output_file_path)
            cmds.intField(fpsFieldName, edit=True, value=30)
            cmds.intField(qualityField, edit=True, value=0)
        else:
            print("[ManyAnims] No CastNotetracks node found — skipping notetrack read/clean.")



        # --- Suppress CoDMayaTools progress bar
        _original_window = cmds.window

        def _silent_window(*args, **kwargs):
            name_arg = args[0] if args and isinstance(args[0], str) else ""
            title = kwargs.get("title", "")
            if (name_arg and name_arg.startswith("wprogress")) or ("Export" in title or "Progress" in title):
                hidden_name = "wprogress_hidden_safe"
                if not _original_window(hidden_name, exists=True):
                    _original_window(hidden_name, title="Hidden Progress", visible=False,
                                     topEdge=-10000, leftEdge=-10000, widthHeight=(1, 1))
                print(f"[ManyAnims] 🧩 Suppressing CoDMayaTools progress window: {name_arg or title}")
                return hidden_name
            return _original_window(*args, **kwargs)

        cmds.window = _silent_window


        # --- Export animation and safely clear notetracks
        try:
            CoDMayaTools.GeneralWindow_ExportSelected('xanim', False)
            castplugin.utilityClearAnimation()

            # -----------------------------
            # Manual Mode Reset Per Anim
            # -----------------------------
            if method_type == "manual":
                try:
                    castplugin.utilityClearAnimation()
                    print("[ManyAnims] Manual mode → resetting scene per anim (CAST)")
                except Exception as e:
                    print(f"[ManyAnims] Manual reset failed: {e}")

            # --- check for Joint Groups before clearing notetracks ---

            # --- Check for specific rig joint groups before clearing notetracks ---
            rig_joint_groups = {"tx:Joints", "iw2:Joints", "iw3:Joints"}
            scene_transforms = set(cmds.ls(type='transform'))

            # Look for any of the exact groups in the scene
            found_rig_groups = rig_joint_groups.intersection(scene_transforms)

            if found_rig_groups:
                print(f"[ManyAnims]  Found special rig joint group(s): {list(found_rig_groups)} → Skipping ClearAndRemoveCastNotetracks()")
            else:
                try:
                    CoDMayaTools.ClearAndRemoveCastNotetracks("xanim")
                    print("[ManyAnims]  Cleared and removed CAST notetracks.")
                except Exception as e:
                    print(f"[ManyAnims]  Failed to clear CAST notetracks: {e}")

        finally:
            cmds.window = _original_window
            update_progress_bar(progress_control, idx)

    # --- Close progress bar
    close_progress_bar()
    print(f"[ManyAnims]  Processed {len(files_to_process)} CAST animation(s).")

    # --- Reset scene to default (layered additives: re-open the scene instead)
    if export_layered_additive:
        reload_scene(reload_path)
    else:
        try:
            castplugin.utilityClearAnimation()
            print("[ManyAnims] Scene cleared after CAST export.")
        except Exception as e:
            print(f"[ManyAnims]  Scene reset failed after CAST export: {e}")

    # --- Reset mode checkboxes
    cmds.menuItem(treyarch_checkbox, edit=True, checkBox=False)
    cmds.menuItem(iw_sh_checkbox, edit=True, checkBox=False)
    print("[ManyAnims] Reset Treyarch/IW-SH checkboxes after CAST export.")
    reset_export_selected_mode()


def reset_export_selected_mode():
    global export_selected_only

    export_selected_only = False

    if cmds.menuItem("exportSelectedMenuItem", exists=True):
        cmds.menuItem("exportSelectedMenuItem", edit=True, checkBox=False)

    print("[ManyAnims] Export Selected Joints mode reset.")

    
def create_menu():
    global treyarch_checkbox, iw_sh_checkbox
    global select_normal_joints_button, select_ads_joints_button

    if cmds.menu("manyAnimsMenu", exists=True):
        cmds.deleteUI("manyAnimsMenu", menu=True)

    cmds.menu("manyAnimsMenu", label="ManyAnims", parent="MayaWindow")
    cmds.menuItem(divider=True)
    cmds.menuItem(label="Import", command=select_anim_files_dialog)
    cmds.menuItem(label="Export", command=set_export_path)
    cmds.menuItem(divider=True)
    treyarch_checkbox = cmds.menuItem(label="Export Treyarch", checkBox=False, command=on_treyarch_checked)
    iw_sh_checkbox = cmds.menuItem(label="Export IW/SH", checkBox=False, command=on_iw_sh_checked)
    global export_selected_menu_item

    export_selected_menu_item = cmds.menuItem(
        "exportSelectedMenuItem",
        label="Export Selected Joints",
        checkBox=False,
        enable=False,  # start disabled
        command=toggle_export_selected_only
    )
    #select_normal_joints_button = cmds.menuItem(label="Select Normal Joints", command=select_normal_joints)
    #select_ads_joints_button = cmds.menuItem(label="Select ADS Joints", command=select_ads_joints)
    cmds.menuItem(divider=True)

    cmds.menuItem(subMenu=True, label="Settings", tearOff=False)
    cmds.menuItem(label="Set Game Prefix...", command=set_game_prefix)
    cmds.menuItem(label="Set Namespace...", command=open_namespace_dialog)
    cmds.menuItem(divider=True)
    cmds.menuItem("cod4ExportMenuItem", label="Export .xanim_export", checkBox=export_cod4, command=toggle_cod4_export)
    cmds.menuItem("bo3ExportMenuItem", label="Export .xanim_bin", checkBox=export_bo3, command=toggle_bo3_export)
    cmds.menuItem(divider=True)
    cmds.menuItem(label="Set Import Location...", command=lambda *args: set_import_location())
    cmds.menuItem(label="Set Export Location...", command=lambda *args: set_export_location())
    cmds.menuItem(divider=True)
    cmds.menuItem("nameRemapMenuItem",
                label="Anim Auto Rename",
                checkBox=use_name_remap,
                command=toggle_name_remap)
    cmds.menuItem("layeredAdditiveMenuItem",
                label="Export Layered Additives",
                checkBox=export_layered_additive,
                command=toggle_layered_additive)

    cmds.setParent("manyAnimsMenu", menu=True)
    cmds.menuItem(label="About", command=show_about_dialog)

    toggle_ui_elements(False)
    # --- Sync UI with saved settings on first load ---
    load_settings()

create_menu()