// Provar notiser i den installerade appen: ber om lov, trycker Tillåt, visar en notis och kontrollerar att den kommer från Aktieanalys.
import { execSync } from 'node:child_process';
const P = 'app.aktieanalys.twa', sh = c => { try { return execSync(c, { encoding: 'utf8', maxBuffer: 5e7, stdio: ['ignore', 'pipe', 'pipe'] }); } catch (e) { return (e.stdout || '') + (e.stderr || ''); } }, vila = s => new Promise(r => setTimeout(r, s * 1000));
sh('adb forward tcp:9333 localabstract:chrome_devtools_remote');
let t; for (let i = 0; i < 15 && !t; i++) { try { t = (await (await fetch('http://127.0.0.1:9333/json')).json()).find(x => x.url.includes('aktieanalys-nine')); } catch {} if (!t) await vila(2); }
if (!t) { console.log('FEL: hittar inte sidan i Chrome'); process.exit(1); }
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r, n) => { ws.onopen = r; ws.onerror = n; });
let id = 0; const vant = {}; ws.onmessage = m => { const d = JSON.parse(m.data); vant[d.id]?.(d); };
const kor = e => new Promise(r => { vant[++id] = d => r(d.result?.exceptionDetails ? 'fel: ' + JSON.stringify(d.result.exceptionDetails).slice(0, 300) : d.result?.result?.value); ws.send(JSON.stringify({ id, method: 'Runtime.evaluate', params: { expression: e, awaitPromise: true, returnByValue: true, userGesture: true } })); });
console.log('före:', await kor('Notification.permission'));
const svar = kor('Notification.requestPermission()'); let klar; svar.then(v => { klar = v; });
for (let i = 0; i < 20 && klar === undefined; i++) {
  await vila(2); sh('adb shell uiautomator dump /sdcard/n.xml'); const x = sh('adb shell cat /sdcard/n.xml');
  const m = x.match(/text="(?:Allow|Tillåt)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/); if (i === 1) sh('adb exec-out screencap -p > bilder/lov.png');
  if (m) { console.log('frågan visas av:', x.match(/package="([^"]+)"/)?.[1], (x.match(/text="([^"]*(?:notif|notis)[^"]*)"/i) || [])[1]); sh(`adb shell input tap ${(+m[1] + +m[3]) / 2} ${(+m[2] + +m[4]) / 2}`); }
}
console.log('svar:', klar);
console.log('visar:', await kor("navigator.serviceWorker.ready.then(r=>r.showNotification('Provnotis',{body:'AB Volvo +5,2 %',badge:'/icons/notis.png',icon:'/icons/icon-192.png',tag:'prov'})).then(()=>'ok')"));
await vila(4); sh('adb shell cmd statusbar expand-notifications'); await vila(3); sh('adb exec-out screencap -p > bilder/notis.png'); sh('adb shell cmd statusbar collapse');
const n = sh('adb shell dumpsys notification --noredact').split('NotificationRecord(').filter(x => /Provnotis/.test(x.slice(0, 6000))).map(x => x.match(/pkg=(\S+)/)?.[1]);
console.log('notisen kom från:', n[0]); ws.close();
const ok = klar === 'granted' && n.includes(P); console.log(ok ? 'NOTISER FUNGERAR' : 'FEL: notisen kom inte från appen'); process.exit(ok ? 0 : 1);
