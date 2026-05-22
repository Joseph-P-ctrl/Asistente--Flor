const { contextBridge } = require("electron");

contextBridge.exposeInMainWorld("flor", {
  version: "0.1.0"
});
