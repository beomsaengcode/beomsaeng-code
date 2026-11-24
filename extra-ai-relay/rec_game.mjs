// 게임 HTML을 프레임 단위로 녹화한다 (11/24 AI 이어달리기 편).
// 실시간 캡처는 소프트웨어 렌더라 프레임이 끊기므로, 페이지 시계를 가짜로 바꿔 한 프레임씩 넘기며 찍는다.
// performance.now · Date.now · requestAnimationFrame · setTimeout · setInterval을 가짜 시계에 묶는다.
// 크롬 위치가 다르면 환경변수 CHROME에 경로를 넣는다.
// 사용: node rec_game.mjs <index.html> <out.mp4> <ff경로 파일> <시작초> <길이초> [fps=30] [쿼리=auto]
//   시작초까지는 화면을 찍지 않고 빨리 돌린다 (게임이 무르익은 장면부터 찍기).
import { spawn } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'
const [file, out, ffFile, startS, lenS, fps = '30', query = 'auto'] = process.argv.slice(2)
const FF = readFileSync(ffFile, 'utf8').trim()
const SHIM = `(() => {
  let T = 0; const base = 1764000000000; const raf = []; let timers = []; let tid = 1
  performance.now = () => T; Date.now = () => base + T
  window.requestAnimationFrame = (cb) => { raf.push(cb); return raf.length }
  window.cancelAnimationFrame = () => {}
  window.setTimeout = (cb, ms = 0, ...a) => { const id = tid++; timers.push({ id, at: T + (+ms || 0), cb, a }); return id }
  window.setInterval = (cb, ms = 0, ...a) => { const id = tid++; timers.push({ id, at: T + (+ms || 1), cb, a, every: Math.max(1, +ms || 1) }); return id }
  window.clearTimeout = window.clearInterval = (id) => { timers = timers.filter((t) => t.id !== id) }
  window.__rafn = () => raf.length
  window.__step = (dt) => {
    T += dt
    for (let k = 0; k < 50; k++) { const due = timers.filter((t) => t.at <= T); if (!due.length) break
      for (const t of due) { if (t.every) t.at += t.every; else timers = timers.filter((x) => x !== t); try { typeof t.cb === 'function' && t.cb(...t.a) } catch (e) { console.error(e) } } }
    const cbs = raf.splice(0); for (const cb of cbs) { try { cb(T) } catch (e) { console.error(e) } }
  }
})()`
const port = 9400 + Math.floor(Math.random() * 300), profile = mkdtempSync(join(tmpdir(), 'recg-'))
const chrome = spawn(process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--window-size=1080,1920', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required', 'about:blank'], { stdio: 'ignore' })
let target; for (let i = 0; i < 60 && !target; i++) { await new Promise((r) => setTimeout(r, 250)); try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page') } catch {} }
const ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener('open', r))
let id = 0; const wait = new Map(); let errs = 0
ws.addEventListener('message', (m) => { const d = JSON.parse(m.data); if (d.id) { wait.get(d.id)?.(d.result); wait.delete(d.id) }
  if (d.method === 'Runtime.exceptionThrown' || (d.method === 'Runtime.consoleAPICalled' && d.params.type === 'error')) errs++ })
const send = (method, params = {}) => new Promise((r) => { const n = ++id; wait.set(n, r); ws.send(JSON.stringify({ id: n, method, params })) })
await send('Runtime.enable'); await send('Page.enable')
await send('Emulation.setDeviceMetricsOverride', { width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false })
await send('Page.addScriptToEvaluateOnNewDocument', { source: SHIM })
await send('Page.navigate', { url: pathToFileURL(file).href + (query ? '?' + query : '') })
const dt = 1000 / Number(fps)
const ev = (e) => send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true })
// 게임 루프가 requestAnimationFrame을 걸 때까지 기다린다 (three.js를 CDN에서 받느라 늦을 수 있다, 최대 30초)
for (let k = 0; k < 120; k++) { await new Promise((r) => setTimeout(r, 250)); if ((await ev('typeof __rafn === "function" && __rafn()')).result.value > 0) break }
// 시작초까지 빨리 돌리기 (화면은 안 찍음, 1초씩 묶어서)
for (let s = 0; s < Number(startS); s++) await ev(`(() => { for (let i = 0; i < ${fps}; i++) __step(${dt}) })()`)
const ffp = spawn(FF, ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', fps, '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', out], { stdio: ['pipe', 'inherit', 'inherit'] })
const n = Math.round(Number(lenS) * Number(fps))
for (let i = 0; i < n; i++) {
  await ev(`__step(${dt})`)
  const p = await send('Page.captureScreenshot', { format: 'jpeg', quality: 92 })
  ffp.stdin.write(Buffer.from(p.data, 'base64'))
}
ffp.stdin.end(); await new Promise((r) => ffp.on('close', r))
const txt = (await ev('document.body.innerText')).result.value.replace(/\s+/g, ' ').slice(0, 120)
console.log(`frames ${n} errors ${errs} | ${txt}`)
ws.close(); chrome.kill(); setTimeout(() => { try { rmSync(profile, { recursive: true, force: true }) } catch {} ; process.exit(0) }, 500)
