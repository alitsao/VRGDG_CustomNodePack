// Renders the project's page frame by frame in headless Chrome and pipes PNG frames to ffmpeg.
//   node capture.mjs <project>                    -> final/video_silent.mp4 + logs/sfx_events.json
//   node capture.mjs <project> 12.5 40 88         -> logs/test_<seconds>.png for each listed video time (seconds)
//   options: --smooth (lanczos upscale instead of crisp pixels)   --size 1920x1080
// The page must set window.ready = true and define window.renderFrame(i), window.TOTAL_FRAMES; optional window.FPS,
// window.SONG_OFFSET (seconds of video before the song starts) and window.SFX_EVENTS ([{t, name, gain}]).
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { spawn, spawnSync } from "node:child_process";
import { createRequire } from "node:module";

const args = process.argv.slice(2);
const ROOT = path.resolve(args[0] || ".");
const smooth = args.includes("--smooth");
const size = args.includes("--size") ? args[args.indexOf("--size") + 1] : "1920x1080";
const tests = args.slice(1).filter(a => /^[\d.]+$/.test(a)).map(Number);

function loadPlaywright() {
  const places = [process.env.CMV_PLAYWRIGHT_DIR, ROOT, process.cwd()].filter(Boolean);
  for (const p of places) { try { return createRequire(path.join(p, "x.js"))("playwright"); } catch { /* try the next place */ } }
  throw new Error("playwright was not found. Run `npm i playwright` in the project folder or set CMV_PLAYWRIGHT_DIR.");
}
function findFfmpeg() {
  const c = process.env.CMV_FFMPEG;
  if (c && fs.existsSync(c)) return c;
  if (spawnSync("ffmpeg", ["-version"]).status === 0) return "ffmpeg";
  throw new Error("ffmpeg was not found. Install it or set CMV_FFMPEG.");
}
const chrome = [process.env.CMV_CHROME, "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe", "/usr/bin/google-chrome",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"].filter(Boolean).find(f => fs.existsSync(f));

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json",
  ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml",
  ".mp3": "audio/mpeg", ".wav": "audio/wav", ".woff2": "font/woff2", ".ttf": "font/ttf" };
const webRoot = fs.realpathSync(path.join(ROOT, "web"));
const server = http.createServer((req, res) => {
  let f;
  try {
    const requestPath = decodeURIComponent(req.url.split("?")[0]);
    f = fs.realpathSync(path.resolve(webRoot, "." + requestPath));
    const relative = path.relative(webRoot, f);
    if (relative === ".." || relative.startsWith(".." + path.sep) || path.isAbsolute(relative)) {
      res.writeHead(404).end();
      return;
    }
  } catch {
    res.writeHead(404).end();
    return;
  }
  fs.readFile(f, (err, buf) => { if (err) { res.writeHead(404); res.end(); } else { res.writeHead(200, { "Content-Type": TYPES[path.extname(f).toLowerCase()] || "application/octet-stream" }); res.end(buf); } });
});
await new Promise((resolve, reject) => server.once("error", reject).listen(0, "127.0.0.1", resolve));
const { chromium } = loadPlaywright();
const browser = await chromium.launch({ headless: true, ...(chrome ? { executablePath: chrome } : {}) });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
let errors = 0;
page.on("pageerror", e => { errors++; console.log("[CMV] PAGE ERROR:", e.message); });
await page.goto(`http://127.0.0.1:${server.address().port}/index.html?capture=1`);
await page.waitForFunction("window.ready === true", null, { timeout: 60000 });
const info = await page.evaluate(() => ({ total: window.TOTAL_FRAMES, fps: window.FPS || 30, offset: window.SONG_OFFSET || 0,
  events: window.SFX_EVENTS || [], w: document.getElementById("cv").width, h: document.getElementById("cv").height }));
const grab = i => page.evaluate(n => { window.renderFrame(n); return document.getElementById("cv").toDataURL("image/png").slice(22); }, i);
fs.mkdirSync(path.join(ROOT, "logs"), { recursive: true }); fs.mkdirSync(path.join(ROOT, "final"), { recursive: true });
if (tests.length) {
  for (const s of tests) fs.writeFileSync(path.join(ROOT, "logs", `test_${s}.png`), Buffer.from(await grab(Math.round(s * info.fps)), "base64"));
  console.log(`[CMV] ${tests.length} test frames (${info.w}x${info.h}); the video is ${info.total} frames, ${(info.total / info.fps).toFixed(1)} s; page errors: ${errors}`);
} else {
  fs.writeFileSync(path.join(ROOT, "logs", "sfx_events.json"), JSON.stringify({ total_seconds: info.total / info.fps, song_offset: info.offset, events: info.events }, null, 1));
  const [ow, oh] = size.split("x").map(Number), crisp = !smooth && ow % info.w === 0 && oh % info.h === 0;
  const ff = spawn(findFfmpeg(), ["-v", "error", "-y", "-f", "image2pipe", "-framerate", String(info.fps), "-c:v", "png", "-i", "-",
    "-vf", `scale=${ow}:${oh}:flags=${crisp ? "neighbor" : "lanczos"}`, "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p",
    path.join(ROOT, "final", "video_silent.mp4")], { stdio: ["pipe", "inherit", "inherit"] });
  for (let i = 0; i < info.total; i++) {
    const buf = Buffer.from(await grab(i), "base64");
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
    if (i % 600 === 0) console.log(`[CMV] frame ${i} of ${info.total}`);
  }
  ff.stdin.end(); await new Promise(r => ff.on("close", r));
  console.log(`[CMV] wrote final/video_silent.mp4 (${info.total} frames, ${ow}x${oh}, ${crisp ? "crisp pixels" : "smooth"}); page errors: ${errors}`);
}
await browser.close(); server.close();
if (errors) process.exitCode = 1;
