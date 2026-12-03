#!/usr/bin/env node
// kordoc MCP 서버를 맥·윈도우 어디서나 띄운다.
// 윈도우의 npx는 npx.cmd라서 셸을 거쳐야 하고, 맥·리눅스에는 cmd가 없다. 그래서 node로 한 번 감싼다.
const { spawn } = require("child_process");
const child = spawn("npx", ["-y", "kordoc@4.7.2", "mcp"], {
  stdio: "inherit",
  shell: process.platform === "win32",
});
// 윈도우는 셸(cmd)을 거쳐 띄우므로 child.kill로는 cmd만 죽고 npx·kordoc이 남는다 → 프로세스 나무째 끈다
const stop = (sig) => {
  if (process.platform === "win32" && child.pid) {
    try { require("child_process").spawnSync("taskkill", ["/pid", String(child.pid), "/T", "/F"], { stdio: "ignore" }); } catch (_) {}
  } else child.kill(sig);
};
for (const sig of ["SIGINT", "SIGTERM"]) process.on(sig, () => stop(sig));
child.on("exit", (code, signal) => process.exit(signal ? 1 : code ?? 0));
child.on("error", (e) => { console.error("kordoc을 띄우지 못했습니다(Node.js·npx 확인): " + e.message); process.exit(1); });
