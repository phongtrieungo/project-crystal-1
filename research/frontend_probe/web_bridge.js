const crystalWasm = createCrystalModule();
window.CrystalProbeWeb = { exchange(intent) {
    return window.crystalModule ? window.crystalModule.ccall("probe_exchange", "string", ["number"], [intent]) :
        '{"error":"Wasm module is not ready"}';
} };
crystalWasm.then(module => { window.crystalModule = module; });
