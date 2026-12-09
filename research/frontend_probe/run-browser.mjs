import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { mkdtemp, readFile, writeFile } from "node:fs/promises";
import { extname, join, resolve } from "node:path";
import { setTimeout as delay } from "node:timers/promises";

const [site, chrome, work, mode] = process.argv.slice(2);
const expected = JSON.parse(await readFile(new URL("./expected.json", import.meta.url), "utf8"));
const root = resolve(site);
const profile = await mkdtemp(join(work, "chrome-"));
const types = { ".html": "text/html", ".js": "text/javascript", ".wasm": "application/wasm" };
const server = createServer(async (request, response) => {
    const file = resolve(root, "." + new URL(request.url, "http://localhost").pathname);
    try {
        if (!file.startsWith(root + "/")) throw new Error("Outside site");
        const bytes = await readFile(file);
        response.writeHead(200, { "Content-Type": types[extname(file)] || "application/octet-stream" });
        response.end(bytes);
    } catch {
        response.writeHead(404).end();
    }
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const origin = "http://127.0.0.1:" + server.address().port;
const browser = spawn(chrome, [
    "--headless", "--user-data-dir=" + profile, "--remote-debugging-port=0",
    "--no-first-run", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "about:blank",
], { stdio: "ignore" });

async function until(fn, description) {
    for (let attempt = 0; attempt < 200; attempt++) {
        try {
            const value = await fn();
            if (value) return value;
        } catch (error) {
            if (attempt === 199) throw error;
        }
        await delay(100);
    }
    throw new Error("Timed out waiting for " + description);
}

let socket;
try {
    const port = await until(async () => (await readFile(join(profile, "DevToolsActivePort"), "utf8")).split("\n")[0],
        "Chrome port");
    const targets = await (await fetch("http://127.0.0.1:" + port + "/json/list")).json();
    socket = new WebSocket(targets.find(t => t.type === "page").webSocketDebuggerUrl);
    await new Promise((resolve, reject) => {
        socket.addEventListener("open", resolve, { once: true });
        socket.addEventListener("error", reject, { once: true });
    });
    const pending = new Map();
    const errors = [];
    let id = 0;
    socket.addEventListener("message", message => {
        const { id, error, result, method, params } = JSON.parse(message.data);
        if (pending.has(id)) {
            const callback = pending.get(id);
            pending.delete(id);
            if (error) callback.reject(error);
            else callback.resolve(result);
        } else if (method === "Runtime.exceptionThrown") {
            errors.push(params.exceptionDetails.exception?.description || params.exceptionDetails.text);
        } else if (method === "Runtime.consoleAPICalled" && params.type === "error") {
            errors.push(params.args.map(arg => arg.value ?? arg.description).join(" "));
        }
    });
    const cdp = (method, params = {}) => new Promise((resolve, reject) => {
        const messageId = ++id;
        pending.set(messageId, { resolve, reject });
        socket.send(JSON.stringify({ id: messageId, method, params }));
    });
    const evaluate = async expression =>
        (await cdp("Runtime.evaluate", { expression, returnByValue: true })).result.value;
    const trace = async () => JSON.parse((await evaluate("document.body?.dataset.crystal")) ?? "[]");

    await cdp("Runtime.enable");
    await cdp("Page.enable");
    await cdp("Emulation.setDeviceMetricsOverride", { width: 800, height: 520, deviceScaleFactor: 1, mobile: false });
    console.log("Browser " + (await cdp("Browser.getVersion")).product);
    await cdp("Page.navigate", { url: origin + "/index.html" });
    await until(async () => (await trace()).length === 1, "rendered Godot startup");
    await evaluate("document.querySelector('canvas').focus()");
    const keys = [
        ["KeyW", "w", 87], mode === "--negative" ? ["KeyW", "w", 87] : ["KeyD", "d", 68],
        ["KeyS", "s", 83], ["KeyD", "d", 68], ["Space", " ", 32],
    ];
    for (const [index, [code, key, keyCode]] of keys.entries()) {
        const params = { code, key, windowsVirtualKeyCode: keyCode };
        await cdp("Input.dispatchKeyEvent", { ...params, type: "keyDown" });
        await cdp("Input.dispatchKeyEvent", { ...params, type: "keyUp" });
        const actual = await until(async () => {
            const history = await trace();
            return history.length > index + 1 ? history[index + 1] : null;
        }, "semantic response " + (index + 2));
        assert.deepEqual(actual, expected[index + 1], "semantic mismatch at row " + (index + 2));
    }
    assert.deepEqual(await trace(), expected);
    assert.deepEqual(errors, [], "runtime errors");
    const capture = await cdp("Page.captureScreenshot", { format: "png" });
    await writeFile(join(work, "browser.png"), Buffer.from(capture.data, "base64"));
    await writeFile(join(work, "browser-trace.json"), JSON.stringify(await trace(), null, 2) + "\n");
    console.log("Browser semantic trace matched all six independent rows");
} finally {
    socket?.close();
    browser.kill();
    server.close();
}
