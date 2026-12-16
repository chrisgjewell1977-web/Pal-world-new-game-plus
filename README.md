# Palworld Mission Editor 0.4.0

Author: Chris Jewell
Navy Veteran

A Windows desktop utility for Steam Palworld saves. It runs offline and does not install anything into the game.

## Install and open it

**For Windows Steam Palworld.** You do not need ChatGPT, Codex, a mod manager, or a subscription.

1. **Install 64-bit Python 3.12.** On the [official Python 3.12.10 page](https://www.python.org/downloads/release/python-31210/), scroll to **Files** and choose **Windows installer (64-bit)**. In the installer, leave **Tcl/Tk and IDLE** and **Python Launcher** enabled. You can keep another Python version alongside it. Having only Python 3.13 or 3.14 will not work with this release.
2. **Download the required dependency; do not run it.** Open the [Palworld Save Editor 1.1.9 release](https://github.com/xyuqikzz/Palworld-Save-Editor/releases/tag/1.1.9). Under **Assets**, download exactly **Palworld-Save-Editor_Windows_1.1.9_d218fd0.exe**. Leave that file in **Downloads**, or select it if this editor asks for its location. Do not download the Source code ZIP, a different release, or the Mac file. The mission editor checks the download and reads the codec and quest catalog from it locally.
3. **Extract this Nexus ZIP.** Right-click the ZIP and choose **Extract All**. Open the extracted folder. Keep **Open Palworld Mission Editor.cmd** and **Palworld Mission Editor.py** together. Do not launch either file from inside the ZIP.
4. **Close Palworld and launch the editor.** Double-click **Open Palworld Mission Editor.cmd**, not the dependency EXE. A console window may stay open while the editor is running. If the editor asks for **Manifest_UFSFiles_Win64.txt**, find Palworld in your Steam Library, then choose **Manage > Browse local files**. Select that exact file from the folder Steam opened. It is not a save file.
5. **Check the selected save and make a backup.** Select the island and then the character. Verify the displayed name, level, and Pal count, then click **Back Up Save** before your first change. Close the editor before launching Palworld again.

## If the editor will not open

| What you see | What to do |
| --- | --- |
| No suitable Python runtime, or Python 3.12 is not found | Install the **64-bit 3.12** release above with the **Python Launcher** enabled. Python 3.14 by itself does not satisfy the requirement. |
| Error about Tkinter or Tcl/Tk | Rerun the Python 3.12 installer and add **Tcl/Tk and IDLE**. |
| The 1.1.9 EXE cannot be found | Keep the exact Windows EXE in Downloads, or select it in the file picker. You do not need to install or run it. |
| The publisher EXE does not match the official release | Replace the dependency download with the exact 1.1.9 asset linked above. If it still does not match, stop. |
| No islands are listed | Start the Windows Steam version of Palworld, create and save a world, quit, then click **Refresh saves**. Xbox and Game Pass saves are not supported. |
| The editor says the save is in use or has changed | Quit Palworld or the server using it. Click **Refresh saves**, select the island and character again, and retry. |
| Other startup error | Leave the console open and include the exact error when reporting it. Do not upload a save file publicly. |

Only **Start New Game with Current Character** needs a clean level-1 template. You do **not** need a new island to view or edit quests, rename, make backups, or restore.

## Missions
- Select a mission to read the word-wrapped description and objectives, when available in the local reference catalog.
- Click the headers to sort. Green rows are completed. Search by title or ID; IDs are hidden from the table.
- Tick rows, then choose Complete Selected or Restart Selected. Restart All clears this character's completed and active mission records.
- Mission actions edit the save, not game-side rewards, achievements, NPC/world state or unlocked waypoints. A reset can reappear when the game offers the quests again; existing world conditions may already be met.
- Most catalog rows are matched to installed asset paths. Current save records also appear. Entries with only a manifest match, no confirmed save ID, or no verified restart layout aren't forced editable.

## Start New Game with Current Character

1. Once in Palworld, create a separate level-1 island and exit the game soon after spawning, without doing quests, catching Pals, or building. Keep this island as a reusable clean template.
2. In the editor, choose the island and character you want to carry over. Select **Start New Game with Current Character**, choose the level-1 template, and type a name for the new island.
3. Open that newly named island from the Palworld menu. Progress starts from the fresh island. The original island and the template are not modified.

Carries the chosen local host's level, appearance, party and Palbox, equipped and carried items including supported dynamic gear data, and unlocked technology. Base structures, chest contents, and the old world and quests stay behind. Move any owned Pals assigned outside the party or Palbox into your Palbox first. Nonempty dimensional storage must also be emptied into the Palbox before transfer. The tool blocks unsupported setups rather than dropping Pals. Both worlds must use the same Steam account and local host slot. The opening cinematic did not replay in the live test and is not a feature promise.

## Rename
Use Rename Island or Rename Character beside the selectors. The editor keeps save IDs unchanged, verifies the renamed records, and makes a backup before applying anything. Close the game before renaming. Pal counts are shown for identification; this editor does not edit Pal stats.

## Backup and restore
Backups are saved under %LOCALAPPDATA%\PalworldMissionEditor\Backups. Restore Backup asks for an island backup folder created by this utility. Select the specific island folder that contains Mission Editor Backup.json, not the top-level Backups folder. It verifies file hashes and island ID, takes a fresh backup, and asks before restoring the full saved island and its characters. A restore rolls back later progress on that island. Different file sets or damaged backups are rejected.

## Scope and credits
Windows Steam saves using the verified FullRelease mission format. No Xbox/WGS claim, network use, live editing, or Workshop support. Windows source, optional CMD launcher, and documentation only: no personal saves, game files, game art, or third-party binary is in this ZIP.
Uses the separately downloaded codec and catalog from [Palworld Save Editor by xyuqikzz](https://github.com/xyuqikzz/Palworld-Save-Editor), based on [Palworld Pal Editor by KrisCris](https://github.com/KrisCris/Palworld-Pal-Editor). Their release and terms govern that requirement. Palworld is a Pocketpair game. This utility is unofficial.
