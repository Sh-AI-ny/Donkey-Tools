import { app } from "../../../scripts/app.js";
import { ComfyWidgets } from "../../../scripts/widgets.js";
import { api } from "../../../scripts/api.js";
import { $el } from "../../../scripts/ui.js";

// ShinyTools: dynamic combo handling for ShinyLoraLoader
const SHINY_LOADER = "ShinyLoraLoader";

app.registerExtension({
  name: "ShinyLoraLoaderExtension",
  init() {
    // Wrap refreshCombo to keep default behavior
    const refreshCombo = app.refreshComboInNodes;
    app.refreshComboInNodes = async function () {
      return await refreshCombo.apply(this, arguments);
    };
  },
  async beforeRegisterNodeDef(nodeType, nodeData, app) {
    if (nodeData.name === SHINY_LOADER) {
      const onAdded = nodeType.prototype.onAdded;
      nodeType.prototype.onAdded = function () {
        onAdded?.apply(this, arguments);
        // Find the 'lora' combo widget and capture its chosen value into hidden 'lora_name'
        const widget = this.widgets.find(w => w.name === "lora");
        if (!widget) return;
        const origCb = widget.callback;
        widget.callback = function() {
          const val = origCb?.apply(this, arguments) ?? this.value;
          // poke the hidden socket to store the selected name
          const hidden = this.node.widgets.find(w => w.name === "lora_name");
          if (hidden) hidden.value = val;
          return val;
        };
      };
    }
  }
}); 