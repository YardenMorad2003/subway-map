// Why this lighter map is here: a phone that could not carry the new one is sent to it, see ../../js/careful.js. This says so once, and offers the new map again, which then starts a step lighter.
{
  const KEY = 'subway-map-open', MAKE = 4, read = k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, v = read(KEY), test = /[?&]test\b/.test(location.search), again = '../?full&again' + (test ? '&test' : '');
  if (v?.make === MAKE && v.gone) {
    const p = document.createElement('p'), a = document.createElement('a'); a.href = again; a.textContent = 'Try the new, more detailed map again'; p.append(a); document.querySelector('#info fieldset')?.before(p);
    if (test || !v.told) {
      const box = document.createElement('section'), line = (tag, css, text) => { const e = document.createElement(tag); e.style.cssText = css; e.textContent = text; box.append(e); return e; }; box.setAttribute('role', 'status');
      box.style.cssText = 'position:fixed;left:8px;right:8px;top:calc(env(safe-area-inset-top) + 62px);max-width:440px;margin:auto;padding:12px 14px;background:#fffdf8f5;color:#1b1c1e;font-size:16px;line-height:1.4;border-radius:14px;z-index:99';
      const run = read('subway-map-test')?.runs?.at(-1), where = test && run && run.at > v.began && !run.done && run.where, button = (text, dark) => line('button', `margin:10px 8px 0 0;min-height:44px;padding:0 18px;border:1px solid #1b1c1e;border-radius:22px;font:600 16px system-ui;background:${dark ? '#1b1c1e' : 'none'};color:${dark ? '#fff' : '#1b1c1e'}`, text);
      line('p', 'margin:0;font-weight:600', v.why?.startsWith('error') ? 'The new map didn’t start on this phone, so here is the lighter one.' : `The new map needed more room than this phone has${where ? `, at “${where}”` : ''}. Here is the lighter one.`);
      if (test) { line('p', 'margin:6px 0 0', 'Please take a screenshot now and send it to Claude in the chat.'); line('pre', 'margin:8px 0 0;font:11px/1.45 ui-monospace,Menlo,monospace;color:#6a6660;white-space:pre-wrap', `${v.why}, step ${v.was}, while ${v.doing || 'opening'}, after ${Math.round((v.at - v.began) / 1000) || 0} s, ${screen.width} x ${screen.height} x ${devicePixelRatio}`); }
      const stay = button('Stay here', true), more = button('Try the new map again'); stay.onclick = () => { box.remove(); try { localStorage.setItem(KEY, JSON.stringify({ ...v, told: true })); } catch {} }; more.onclick = () => { location.href = again; }; document.body.append(box);
    }
  }
}
