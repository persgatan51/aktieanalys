// Provar notiser i den installerade appen: ber om lov, trycker Tillåt, visar en notis och kontrollerar att den kommer från Aktieanalys.
import { execSync } from 'node:child_process';
const P = 'app.aktieanalys.twa', sh = c => { try { return execSync(c, { encoding: 'utf8', maxBuffer: 5e7, stdio: ['ignore', 'pipe', 'pipe'] }); } catch (e) { return (e.stdout || '') + (e.stderr || ''); } }, vila = s => new Promise(r => setTimeout(r, s * 1000));
sh('adb forward tcp:9333 localabstract:chrome_devtools_remote');
let t; for (let i = 0; i < 15 && !t; i++) { try { t = (await (await fetch('http://127.0.0.1:9333/json')).json()).find(x => x.url.includes('aktieanalys-nine')); } catch {} if (!t) await vila(2); }
if (!t) { console.log('FEL: hittar inte sidan i Chrome'); process.exit(1); }
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r, n) => { ws.onopen = r; ws.onerror = n; });
let id = 0; const vant = {}; ws.onmessage = m => { const d = JSON.parse(m.data); vant[d.id]?.(d); };
const kor = e => new Promise(r => { vant[++id] = d => r(d.result?.exceptionDetails ? 'fel: ' + JSON.stringify(d.result.exceptionDetails).slice(0, 300) : d.result?.result?.value); ws.send(JSON.stringify({ id, method: 'Runtime.evaluate', params: { expression: e, awaitPromise: true, returnByValue: true, userGesture: true } })); });

const [, , vad, namn] = process.argv;
console.log(namn, 'läge:', await kor("Promise.all([Notification.permission,navigator.permissions.query({name:'notifications'}).then(p=>p.state)]).then(x=>x.join('/'))"), '| appen i Android:', (sh('adb shell dumpsys package ' + P).match(/POST_NOTIFICATIONS: granted=[^\n]*/) || ['lov saknas i apk'])[0], '| version', (sh('adb shell dumpsys package ' + P).match(/versionName=\S+/) || [])[0]);
if (vad !== 'titta') {
  let klar; kor('Notification.requestPermission()').then(v => { klar = v; });
  for (let i = 0; i < 9 && klar === undefined; i++) {
    await vila(2); sh('adb shell uiautomator dump /sdcard/n.xml'); const x = sh('adb shell cat /sdcard/n.xml');
    if (i === 1) sh(`adb exec-out screencap -p > bilder/${namn}.png`);
    const m = x.match(vad === 'ja' ? /text="(?:Allow|Continue)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/ : /text="(?:Don.t allow|Don’t allow|Block|No thanks)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/);
    if (m) { console.log(namn, 'fråga från', x.match(/package="([^"]+)"/)?.[1]); sh(`adb shell input tap ${(+m[1] + +m[3]) / 2} ${(+m[2] + +m[4]) / 2}`); }
  }
  console.log(namn, 'svar:', klar);
}
ws.close(); process.exit(0);
