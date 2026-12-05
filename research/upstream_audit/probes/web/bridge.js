(() => {
    let probe;
    createCrystalProbe().then(module => {
        probe = module;
        probe._probe_reset();
    }).catch(error => {
        document.body.dataset.audit = String(error);
    });
    window.crystalProbe = {
        is_ready: () => Boolean(probe),
        step: command => probe._probe_tick(command),
        ticks: () => probe._probe_ticks(),
        digest: () => probe._probe_digest() >>> 0,
        publish: result => {
            document.body.dataset.audit = result;
            console.log("Crystal audit:", result);
        },
    };
})();
