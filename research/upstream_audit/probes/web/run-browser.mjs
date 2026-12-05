import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { mkdtemp, readFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { extname, join, resolve } from "node:path";
import { setTimeout as delay } from "node:timers/promises";

const [site, expectedFile, chrome] = process.argv.slice(2);
const payload = (await readFile(expectedFile, "utf8")).trimEnd();
const expectedDigest = payload.split("\n")[2].split(",").at(-1);
const directory = await mkdtemp(join(tmpdir(), "crystal-chrome-"));
const types = { ".html": "text/html", ".js": "text/javascript", ".wasm": "application/wasm" };
const server = createServer(async (request, response) => {
    const root = resolve(site);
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
    "--headless", "--user-data-dir=" + directory, "--remote-debugging-port=0",
    "--no-first-run", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "about:blank",
], { stdio: "ignore" });

async function until(fn, description) {
    for (let attempt = 0; attempt < 200; attempt++) {
        try {
            const result = await fn();
            if (result) return result;
        } catch (error) {
            if (attempt === 199) throw error;
        }
        await delay(150);
    }
    throw new Error("Timed out waiting for " + description);
}

let socket;
try {
    const port = await until(async () => (await readFile(join(directory, "DevToolsActivePort"), "utf8")).split("\n")[0], "Chrome");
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
    const evaluate = async expression => (await cdp("Runtime.evaluate", { expression, returnByValue: true })).result.value;

    await cdp("Runtime.enable");
    await cdp("Page.enable");
    console.log("Browser: " + (await cdp("Browser.getVersion")).product);
    await cdp("Page.navigate", { url: origin + "/standalone.html" });
    assert.equal(await until(() => evaluate("document.body?.dataset.result"), "standalone result"), "ready");
    assert.equal(await evaluate("document.querySelector('#trace').textContent"), payload);
    console.log("Standalone trace matches native output");

    if (process.env.STANDALONE_ONLY !== "1") {
        await cdp("Page.navigate", { url: origin + "/index.html" });
        const state = () => evaluate("document.body?.dataset.audit");
        assert.equal(await until(state, "Godot startup"), "ready ticks=0 digest=0");
        await evaluate("document.querySelector('canvas').focus()");
        const press = async (key, virtualCode) => {
            const params = { code: "Key" + key, key: key.toLowerCase(), windowsVirtualKeyCode: virtualCode };
            await cdp("Input.dispatchKeyEvent", { ...params, type: "keyDown" });
            await cdp("Input.dispatchKeyEvent", { ...params, type: "keyUp" });
        };
        await press("A", 65);
        await until(async () => (await state())?.startsWith("input ticks=1 "), "first input");
        await press("B", 66);
        const input = await until(async () => {
            const value = await state();
            return value?.startsWith("input ticks=2 ") ? value : null;
        }, "second input");
        assert.equal(input, "input ticks=2 digest=" + expectedDigest);
        await press("S", 83);
        assert.equal(await until(async () => {
            const value = await state();
            return value?.startsWith("saved ") ? value : null;
        }, "Godot save"), input.replace("input", "saved"));
        await delay(6500);
        await cdp("Page.reload", { ignoreCache: true });
        assert.equal(await until(async () => {
            const value = await state();
            return value?.startsWith("loaded ") ? value : null;
        }, "Godot reload"), input.replace("input", "loaded"));
        console.log("Godot input, save and browser reload passed: " + await state());
    }
    assert.deepEqual(errors, [], "Browser runtime and console errors");
    console.log("Browser runtime and console errors: 0");
} finally {
    socket?.close();
    browser.kill();
    server.closeAllConnections();
    server.close();
}
