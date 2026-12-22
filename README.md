# InfoSystem v3.1
- **The panel database now updates itself.** Every Monday, a GitHub Action looks for new panels in the arkos4clone, dArkOSRE-R36 and R36S-DTB repositories and adds them to `panels.db` and `InfoSystem.sh`.

- When a panel is not recognized and the console is online, the latest `panels.db` is downloaded and the detection is run again. Without internet, the built-in database is used.

- A new release is published automatically each time new panels are added.

- Manual update: `./InfoSystem.sh --update`

- To correct a panel name, edit `panels.db`: `InfoSystem.sh` is refreshed automatically.

# InfoSystem v3.0
- 41 panel sequences / 45 board variants in the database (13 in v2.0): original R36S panels 0-4 and V22, R36S clones Type1 / Type2, Soy Sauce panels 1-5, R36S Plus, R36 Max / Max2 / Ultra, R46H, R40S, R50H, U8, G350, RG351, RGB10, RGB20S...

- The panel is now read directly from the device-tree, `dtc` is no longer needed. This also fixes panels that could never match (e.g. Soy Sauce V04).

- When the panel is not in the database, the closest known one is displayed with a `~` and a similarity percentage, and `InfoSystem_panel_report.txt` is saved next to the script. Open an issue with this file to get your panel added.

- New lines on screen: device model, panel controller, resolution, kernel.

- SSH usage: `./InfoSystem.sh --panel` or `./InfoSystem.sh --report`

Panel data comes from the DTB files of [arkos4clone](https://github.com/lcdyk0517/arkos4clone), [dArkOSRE-R36](https://github.com/southoz/dArkOSRE-R36) and [R36S-DTB](https://github.com/AeolusUX/R36S-DTB).

# InfoSystem v2.0 
This is a new version of InfoSystem with @lcdyk0517 collaboration. Thank's to him

- All the panel information for both arkos4clone and r3xs. 

- New way to detect the panel by panel-init-sequence and reset-gpios in the panels. 

- Added display refresh rate information.

- Adjusted the version number retrieval. 

# InfoSystem v1.0
This script is used to :
- Know the panel of your console,
- The total, used and free memory,
- The total, used and free size of each inserted sd
- The version of the installed arkos

# Installation 
Install only InfoSystem.sh in roms/tools or roms2/tools if 2 sd cards

# Update
Update panels if new ones are added => internet connection required

https://ko-fi.com/jason3x
