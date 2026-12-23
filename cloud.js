/* Inloggning och lagring i Supabase. Laddas före app.js.
   app.js använder window.aktieLoad(fil) för siffrorna och window.claude.use('db'|'user') för det egna. */
const APP_VERSION = 13;   // samma nummer i version.json och CACHE i sw.js
(() => {
  const sb = window.__SB__ || window.supabase.createClient(window.AKTIE.URL, window.AKTIE.KEY, { auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true } });
  const $ = q => document.querySelector(q);
  const must = ({ data, error }) => { if (error) throw error; return data; };
  let signOut, uid = null, recovery = false, started = false, start;
  const gate = new Promise(r => { start = r; });

  /* Siffrorna: senaste versionen sparas i webbläsaren så att appen startar snabbt och fungerar utan nät. */
  const DB = 'aktie-data', cacheUrl = n => location.origin + '/__data/' + n;
  const cache = async () => { try { return await caches.open(DB); } catch { return null; } };
  let stamps;
  window.aktieAt = {};   // när varje fil sparades
  const getStamps = () => stamps ??= sb.from('aktie_data').select('name,updated_at').then(must).then(l => Object.fromEntries(l.map(x => [x.name, x.updated_at])));
  window.aktieLoad = async n => {
    await gate;
    const c = await cache(), old = await c?.match(cacheUrl(n));
    if (old) window.aktieAt[n] = old.headers.get('x-stamp');
    let s; try { s = (await getStamps())[n]; } catch (e) { stamps = null; if (old) return old.json(); throw e; }
    if (old && s && old.headers.get('x-stamp') === s) return old.json();
    try {
      const row = must(await sb.from('aktie_data').select('data,updated_at').eq('name', n).single());
      try { await c?.put(cacheUrl(n), new Response(JSON.stringify(row.data), { headers: { 'content-type': 'application/json', 'x-stamp': row.updated_at } })); } catch {}
      window.aktieAt[n] = row.updated_at;
      return row.data;
    } catch (e) { if (old) return old.json(); throw e; }
  };

  /* Aktuell kurs för en aktie, via funktionen aktie-kurs. */
  window.aktieLive = async s => must(await sb.functions.invoke('aktie-kurs', { body: { s } }));
  /* Alla kurser. Funktionen hämtar nya högst en gång i kvarten, annars svarar den med de sparade. */
  window.aktieKurser = async () => must(await sb.functions.invoke('aktie-kurs', { body: { alla: true } }));

  /* Dagens nyheter från bolagen, högst en hämtning var femte minut. Äldre nyheter ligger i detail-*. */
  let nytt, nyttAt = 0;
  window.aktieNytt = () => { if (!nytt || Date.now() - nyttAt > 300e3) { nyttAt = Date.now(); nytt = sb.from('aktie_data').select('data').eq('name', 'nyheter-nu').maybeSingle().then(must).then(r => r?.data || null).catch(() => { nytt = null; return null; }); } return nytt; };

  /* Notiser på den här telefonen. Funktionen aktie-notis skickar dem. */
  const swReg = () => Promise.race([navigator.serviceWorker.ready, new Promise((_, n) => setTimeout(() => n(new Error('Appen är inte redo. Stäng den, öppna igen och prova på nytt.')), 8000))]);
  const b64 = b => Uint8Array.from(atob((b + '='.repeat((4 - b.length % 4) % 4)).replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
  const spara = async s => { const j = s.toJSON(); must(await sb.from('aktie_push').upsert({ user_id: uid, endpoint: j.endpoint, p256dh: j.keys.p256dh, auth: j.keys.auth })); };
  window.aktiePush = {
    stod: 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window,
    async pa() { if (!this.stod || Notification.permission !== 'granted') return false; const s = await (await swReg()).pushManager.getSubscription(); if (s) spara(s).catch(() => {}); return !!s; },
    async start() {
      if (await Notification.requestPermission() !== 'granted') throw new Error('Notiser är inte tillåtna. Tillåt dem för Aktieanalys i telefonens inställningar och prova igen.');
      const reg = await swReg(), { publik } = must(await sb.functions.invoke('aktie-notis', { body: { nyckel: true } }));
      await (await reg.pushManager.getSubscription())?.unsubscribe();
      await spara(await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: b64(publik) }));
    },
    async stopp() { if (!this.stod) return; const s = await (await swReg()).pushManager.getSubscription(); if (!s) return; must(await sb.from('aktie_push').delete().eq('endpoint', s.endpoint)); await s.unsubscribe(); },
    async prov() { const r = must(await sb.functions.invoke('aktie-notis', { body: { test: true } })); if (!r.skickade) throw new Error('Notisen kom inte iväg. Stäng av notiserna, slå på dem igen och prova på nytt.'); }
  };
  navigator.serviceWorker?.addEventListener('message', e => { if (typeof e.data?.hash === 'string') location.hash = e.data.hash; });

  /* Det egna: portfölj, bevakning, aktiehus, skola och algoritmer. En rad per dokument. */
  const T = () => sb.from('aktie_docs');
  const db = {
    collection: () => ({ get: async () => ({ docs: must(await T().select('id,data')).map(r => ({ id: r.id, data: () => r.data })), metadata: { fromCache: false } }) }),
    doc: p => {
      const id = p.split('/').pop();
      return {
        set: async data => { must(await T().upsert({ user_id: uid, id, data, updated_at: new Date().toISOString() })); },
        delete: async () => { must(await T().delete().eq('id', id)); }
      };
    }
  };
  window.claude = { use: async n => n === 'db' ? db : n === 'user' ? { id: async () => uid } : null };

  /* Inloggning */
  const FEL = [[/invalid login/i, 'Fel e-post eller lösenord.'], [/not confirmed/i, 'Bekräfta din e-post först. Länken finns i mejlet du fick när kontot skapades.'], [/rate|too many|security purposes/i, 'För många försök. Vänta en stund och prova igen.'], [/password should|weak/i, 'Välj ett längre lösenord, minst 8 tecken.'], [/different from the old/i, 'Välj ett annat lösenord än det du hade.'], [/fetch|network/i, 'Ingen kontakt med servern. Kontrollera nätet och prova igen.']];
  const fel = e => (FEL.find(([r]) => r.test(e?.message || '')) || [0, 'Det gick inte. Prova igen.'])[1];
  const nav = on => { document.querySelectorAll('header nav,.find,.ikon,#tid').forEach(x => { x.hidden = !on; }); };
  function box(h) { nav(false); $('#main').innerHTML = `<section class="login">${h}</section>`; }
  function login(msg = '') {
    box(`<h1>Logga in</h1><p>Använd samma e-post och lösenord som i PT-kingen.</p>
      <form id="lf"><label for="le">E-post</label><input id="le" type="email" autocomplete="username" required>
      <label for="lp">Lösenord</label><input id="lp" type="password" autocomplete="current-password" required>
      <button class="pri">Logga in</button></form><p id="lm" role="status"></p><p><button class="lnk" id="lg">Glömt lösenordet?</button></p>`);
    const m = t => { $('#lm').textContent = t; }; m(msg);
    $('#lf').onsubmit = async e => {
      e.preventDefault(); const b = $('#lf button'); b.disabled = true; m('Loggar in …');
      try { must(await sb.auth.signInWithPassword({ email: $('#le').value.trim(), password: $('#lp').value })); await enter(); }
      catch (x) { if ($('#lm')) { m(fel(x)); b.disabled = false; } }
    };
    $('#lg').onclick = async () => {
      const email = $('#le').value.trim(); if (!email) { m('Skriv din e-post först.'); $('#le').focus(); return; }
      try { must(await sb.auth.resetPasswordForEmail(email, { redirectTo: location.origin + '/' })); m('Om kontot finns kommer ett mejl med en länk.'); } catch (x) { m(fel(x)); }
    };
  }
  function newPass() {
    box(`<h1>Välj nytt lösenord</h1><p>Det nya lösenordet gäller även i PT-kingen.</p><form id="nf"><label for="np">Nytt lösenord</label><input id="np" type="password" autocomplete="new-password" minlength="8" required><button class="pri">Spara</button></form><p id="lm" role="status"></p>`);
    $('#nf').onsubmit = async e => { e.preventDefault(); try { must(await sb.auth.updateUser({ password: $('#np').value })); recovery = false; await enter(); } catch (x) { $('#lm').textContent = fel(x); } };
  }
  async function enter() {
    const { data: { session } } = await sb.auth.getSession();
    if (recovery) return newPass();
    if (!session) return login();
    uid = session.user.id;
    let ok; try { ok = must(await sb.from('aktie_access').select('user_id')).length > 0; if (ok) localStorage.setItem('aktie-uid', uid); }
    catch { ok = localStorage.getItem('aktie-uid') === uid; if (!ok) return login('Ingen kontakt med servern. Kontrollera nätet och prova igen.'); }
    if (!ok) { await sb.auth.signOut({ scope: 'local' }); return login('Det här kontot har inte tillgång till Aktieanalys.'); }
    if (started) return; started = true;
    nav(true); $('#main').innerHTML = '<p class="load">Hämtar bolagen …</p>';
    signOut = async () => {
      if (!confirm('Vill du logga ut? Det som är sparat finns kvar till nästa gång.')) return;
      try { await window.aktieSaved?.(); } catch {}
      try { await window.aktiePush.stopp(); } catch {}
      await sb.auth.signOut({ scope: 'local' });
      Object.keys(localStorage).filter(k => k.startsWith('aktie-')).forEach(k => localStorage.removeItem(k));
      try { await caches.delete(DB); } catch {}
      location.href = '/';
    };
    if (/access_token|error=|code=/.test(location.hash + location.search)) history.replaceState(null, '', '/');
    start();
  }
  sb.auth.onAuthStateChange(ev => { if (ev === 'PASSWORD_RECOVERY') { recovery = true; if (!started) newPass(); } });
  window.aktieReady = gate;

  /* Uppdatering: ny version av appen (version.json) eller nya siffror från kvällens hämtning (aktie_data). */
  const reload = async () => { try { await window.aktieSaved?.(); const r = await navigator.serviceWorker?.getRegistration(); await r?.update(); } catch {} location.reload(); };
  async function check() {
    const [v, s] = await Promise.all([
      fetch('/version.json?t=' + Date.now(), { cache: 'no-store' }).then(r => { if (!r.ok) throw 0; return r.json(); }),
      sb.from('aktie_data').select('updated_at').eq('name', 'meta').single().then(must)
    ]);
    const had = stamps ? (await stamps).meta : null;
    return { app: v.v > APP_VERSION ? v : null, data: !!had && s.updated_at !== had, at: s.updated_at };
  }
  const news = u => u.app ? 'Det finns en ny version av appen.' : 'Det finns nya siffror.';
  let last = 0;
  async function autoCheck() {
    if (!started || document.hidden || Date.now() - last < 60e3) return; last = Date.now();
    try { const u = await check(); if (!u.app && !u.data) return; const n = $('#nytt'); n.innerHTML = `<div><span>${news(u)}</span><button class="pri">Uppdatera</button></div>`; n.hidden = false; $('#nytt button').onclick = reload; } catch {}
  }
  setInterval(autoCheck, 30 * 60e3);
  document.addEventListener('visibilitychange', autoCheck);

  /* Inställningar */
  const TEMA = { auto: 'Som telefonen', light: 'Ljust', dark: 'Mörkt' };
  function setTheme(t) {
    const r = document.documentElement;
    if (t === 'auto') { localStorage.removeItem('tema'); delete r.dataset.theme; } else { localStorage.setItem('tema', t); r.dataset.theme = t; }
    document.querySelectorAll('meta[name=theme-color]').forEach((m, i) => { m.content = (t === 'auto' ? i === 1 : t === 'dark') ? '#0f1217' : '#ffffff'; });
  }
  window.aktieSettings = (main, meta) => {
    const now = localStorage.getItem('tema') || 'auto';
    main.innerHTML = `<h1>Inställningar</h1>
      <section class="kort"><h2>Utseende</h2><div class="seg" id="tema" role="group" aria-label="Utseende">${Object.entries(TEMA).map(([k, n]) => `<button data-t="${k}" class="${k === now ? 'on' : ''}" aria-pressed="${k === now}">${n}</button>`).join('')}</div></section>
      <section class="kort"><h2>Uppdatera appen</h2><p>Du har version ${APP_VERSION}. Kurserna uppdateras varje kvart medan börsen är öppen. Bokslut och aktiehusens råd uppdateras varje vardagskväll.</p>
        <button id="sok">Sök efter uppdatering</button><p id="sokm" role="status" style="margin-top:12px"></p></section>
      <section class="kort" id="nset"></section>
      <section class="kort"><h2>Konto</h2><button id="ut">Logga ut</button></section>`;
    $('#tema').onclick = e => { const b = e.target.closest('button'); if (!b) return; setTheme(b.dataset.t); $('#tema').querySelectorAll('button').forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', x === b); }); };
    $('#ut').onclick = () => signOut();
    $('#sok').onclick = async () => {
      const b = $('#sok'), m = $('#sokm'); b.disabled = true; m.textContent = 'Söker …';
      try {
        const [u] = await Promise.all([check(), window.aktieFresh?.(true)]); if (!m.isConnected) return;
        if (!u.app && !u.data) { m.textContent = 'Du har den senaste versionen. ' + $('#tid').textContent + '.'; b.disabled = false; return; }
        m.textContent = news(u) + (u.app?.notes?.length ? ' Nytt: ' + u.app.notes.join('. ') + '.' : ''); b.textContent = 'Uppdatera nu'; b.className = 'pri'; b.disabled = false; b.onclick = reload;
      } catch { m.textContent = 'Det gick inte att söka. Kontrollera nätet och prova igen.'; b.disabled = false; }
    };
  };
  addEventListener('DOMContentLoaded', () => enter().catch(() => login('Ingen kontakt med servern. Kontrollera nätet och prova igen.')));

  /* Ny version av appen: ta över direkt, ladda om nästa gång appen öppnas från bakgrunden. */
  if ('serviceWorker' in navigator && !window.__SB__) {
    navigator.serviceWorker.register('/sw.js').catch(() => {});
    let away = 0;
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) { away = Date.now(); return; }
      if (away && Date.now() - away > 3600e3 && !document.querySelector('main input:focus,main textarea:focus')) location.reload();
    });
  }
})();
