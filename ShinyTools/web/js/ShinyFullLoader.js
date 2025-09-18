/* eslint-disable no-undef */
import { app }            from "/scripts/app.js";
import { ComfyWidgets }   from "/scripts/widgets.js";

/*  This file is served as:
      /extensions/ShinyTools/js/ShinyFullLoader.js
    Any path that starts with "/scripts/…" is resolved to the core
    ComfyUI JS bundle, so we use absolute imports.
*/

app.registerExtension({
  name: "Shiny.FullLoader.UI",
  async nodeCreated(node) {
    if (node.comfyClass !== "ShinyFullLoader") return;

    // grab existing widgets ------------------------------------
    const wBatch   = node.widgets.find(w => w.name === "batch_mode");
    const wFolder  = node.widgets.find(w => w.name === "folder_path");
    const wPattern = node.widgets.find(w => w.name === "file_pattern");
    const wRecurs  = node.widgets.find(w => w.name === "recursive");

    // helpers --------------------------------------------------
    const refreshFileList = async () => {
      try {
        const r = await fetch("/shiny_full_loader/list_files", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            folder_path : wFolder.value,
            file_pattern: wPattern.value,
            recursive   : wRecurs.value,
          })
        });
        const { files=[] } = await r.json();
        console.log("[ShinyFullLoader] Found files:", files.length);
        node.setDirtyCanvas(true, true);
      } catch (err) {
        console.error("[ShinyFullLoader] list_files:", err);
      }
    };

    // wire-up callbacks ---------------------------------------
    wFolder.callback  = refreshFileList;
    wPattern.callback = refreshFileList;
    wRecurs.callback  = refreshFileList;

    // first-time init
    refreshFileList();
  }
}); 