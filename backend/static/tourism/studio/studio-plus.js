/* =====================================================================
   HUAGURUNCHO 360° · Tour 360 Studio interactivo
   - Asistente por pasos y estados vacíos
   - Mapa ↔ 360: cono de visión, calibración visual del norte
   - Autoguardado con «Deshacer», menú contextual y arrastre de puntos en el 360
   - Reordenar paradas, subida masiva de fotos 360 y GPX arrastrando archivos
   - Vista previa en celular, publicar, transiciones, recorrido guiado
   Depende de window.Studio (definido en studio.html).
   ===================================================================== */
(function () {
  'use strict';

  var S = window.Studio;
  if (!S) { console.warn('StudioPlus: window.Studio no está disponible.'); return; }

  var BASE = '/admin/tourism/route/' + S.routePk + '/studio/';
  var TOUR_KEY = 'h360-studio-tour-v1';

  // ------------------------------------------------------------------
  // Utilidades
  // ------------------------------------------------------------------
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(str) { return S.escapeHtml(str); }
  function el(tag, cls, html) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (html != null) node.innerHTML = html;
    return node;
  }
  function isTyping(evt) {
    var t = evt.target;
    return t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable);
  }
  function norm360(d) { return ((d % 360) + 360) % 360; }
  function norm180(d) { return ((d + 180) % 360 + 360) % 360 - 180; }
  function toRad(d) { return d * Math.PI / 180; }
  function toDeg(r) { return r * 180 / Math.PI; }
  function hasGps(sc) { return sc && sc.latitude != null && sc.longitude != null && sc.latitude !== '' && sc.longitude !== ''; }

  function bearing(lat1, lng1, lat2, lng2) {
    var p1 = toRad(lat1), p2 = toRad(lat2), dl = toRad(lng2 - lng1);
    var x = Math.sin(dl) * Math.cos(p2);
    var y = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
    return norm360(toDeg(Math.atan2(x, y)));
  }
  function destination(lat, lng, brg, distM) {
    var R = 6371000, d = distM / R, b = toRad(brg), p1 = toRad(lat), l1 = toRad(lng);
    var p2 = Math.asin(Math.sin(p1) * Math.cos(d) + Math.cos(p1) * Math.sin(d) * Math.cos(b));
    var l2 = l1 + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(p1), Math.cos(d) - Math.sin(p1) * Math.sin(p2));
    return [toDeg(p2), toDeg(l2)];
  }

  function api(path, opts) {
    opts = opts || {};
    var init = { method: opts.method || 'POST', credentials: 'same-origin', headers: { 'X-CSRFToken': S.csrfToken }, keepalive: !!opts.keepalive };
    if (opts.json !== undefined) {
      init.headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(opts.json);
    } else if (opts.form) {
      init.body = opts.form;
    }
    if (init.method === 'GET') delete init.body;
    var url = path.charAt(0) === '/' ? path : BASE + path;
    return fetch(url, init).then(function (res) {
      return res.text().then(function (text) {
        var data = null;
        try { data = text ? JSON.parse(text) : null; } catch (_) { data = null; }
        if (!res.ok) {
          var err = new Error((data && data.detail) || ('Error ' + res.status));
          err.status = res.status;
          throw err;
        }
        return data;
      });
    });
  }

  function scene(uuid) { return S.scenes.find(function (s) { return s.uuid === uuid; }) || null; }
  function mergeScene(data) {
    var sc = scene(data.uuid);
    if (sc) Object.keys(data).forEach(function (k) { sc[k] = data[k]; });
    return sc;
  }
  function refreshList() {
    return htmx.ajax('GET', BASE + 'scenes/', { target: '#scenes-list-container', swap: 'innerHTML' });
  }
  function refreshInspector() {
    if (!S.activeSceneUuid) return;
    htmx.ajax('GET', BASE + 'scene-inspector/' + S.activeSceneUuid + '/', { target: '#scene-inspector-panel', swap: 'innerHTML' });
  }

  // ------------------------------------------------------------------
  // Aviso con «Deshacer» y pila de deshacer
  // ------------------------------------------------------------------
  var undoStack = [];
  var snackTimer = null;
  var snackbar = el('div', 'sp-snackbar');
  snackbar.setAttribute('role', 'status');
  snackbar.setAttribute('aria-live', 'polite');
  document.body.appendChild(snackbar);

  function snack(message, undoFn, ms) {
    clearTimeout(snackTimer);
    snackbar.innerHTML = '<span class="sp-snack-msg"></span>';
    snackbar.firstChild.textContent = message;
    if (undoFn) {
      var btn = el('button', null, 'Deshacer');
      btn.type = 'button';
      btn.onclick = function () { hideSnack(); runUndo(undoFn); };
      snackbar.appendChild(btn);
    }
    snackbar.classList.add('is-visible');
    snackTimer = setTimeout(hideSnack, ms || 6000);
  }
  function hideSnack() { snackbar.classList.remove('is-visible'); }

  function pushUndo(label, fn) { undoStack.push({ label: label, fn: fn }); if (undoStack.length > 30) undoStack.shift(); }
  function runUndo(fn) {
    var idx = -1;
    for (var i = undoStack.length - 1; i >= 0; i--) { if (undoStack[i].fn === fn) { idx = i; break; } }
    if (idx >= 0) undoStack.splice(idx, 1);
    Promise.resolve(fn()).catch(function (e) { snack('No se pudo deshacer: ' + e.message); });
  }
  function undoLast() {
    var item = undoStack.pop();
    if (!item) { snack('No hay nada que deshacer'); return; }
    Promise.resolve(item.fn()).then(function () { snack('Deshecho: ' + item.label); })
      .catch(function (e) { snack('No se pudo deshacer: ' + e.message); });
  }

  // ------------------------------------------------------------------
  // Autoguardado del inspector
  // ------------------------------------------------------------------
  var pending = {};          // { sceneUuid: { field: value } }
  var saveTimer = null;
  var inflight = Promise.resolve();

  function noteState(state, undoFn) {
    var note = $('#save-indicator');
    if (!note) return;
    note.classList.remove('is-saving', 'is-error');
    if (state === 'saving') {
      note.classList.add('is-saving');
      note.innerHTML = '<span class="insp-autosave-dot"></span>Guardando…';
    } else if (state === 'error') {
      note.classList.add('is-error');
      note.innerHTML = '<span class="insp-autosave-dot"></span>No se pudo guardar. Revisa el valor.';
    } else if (state === 'saved') {
      note.innerHTML = '<span class="insp-autosave-dot"></span>Guardado';
      if (undoFn) {
        var b = el('button', null, 'Deshacer');
        b.type = 'button';
        b.onclick = function () { runUndo(undoFn); };
        note.appendChild(b);
      }
    } else {
      note.innerHTML = '<span class="insp-autosave-dot"></span>Los cambios se guardan solos';
    }
  }

  function queueField(input) {
    var form = input.closest('#scene-inspector-form');
    if (!form) return;
    var uuid = form.getAttribute('data-scene-uuid');
    pending[uuid] = pending[uuid] || {};
    pending[uuid][input.name] = input.value;
    S.setDirty(true);
    noteState('saving');
    clearTimeout(saveTimer);
    saveTimer = setTimeout(flushSaves, 700);
  }

  function flushSaves(keepalive) {
    clearTimeout(saveTimer);
    var batch = pending;
    pending = {};
    var uuids = Object.keys(batch);
    if (!uuids.length) return inflight;
    inflight = inflight.then(function () {
      return Promise.all(uuids.map(function (uuid) {
        return saveScene(uuid, batch[uuid], { keepalive: keepalive, fromInspector: true });
      }));
    }).then(function () {
      if (!Object.keys(pending).length) S.setDirty(false);
    }).catch(function () {});
    return inflight;
  }

  function saveScene(uuid, fields, opts) {
    opts = opts || {};
    setSyncPill('syncing');
    return api('scene/' + uuid + '/patch/', { json: fields, keepalive: opts.keepalive }).then(function (data) {
      var sc = mergeScene(data.scene);
      var previous = data.previous || {};
      var undoFn = opts.noUndo ? null : function () {
        return saveScene(uuid, previous, { noUndo: true, refreshInspector: true }).then(function () { snack('Cambio deshecho'); });
      };
      if (undoFn) pushUndo(opts.label || 'edición de la parada', undoFn);
      if (opts.fromInspector) {
        noteState('saved', undoFn);
        Object.keys(fields).forEach(function (f) {
          var input = $('#scene-inspector-form [name="' + f + '"]');
          if (input) { input.classList.remove('input-saved-flash'); void input.offsetWidth; input.classList.add('input-saved-flash'); }
        });
        updateInspectorHeader(sc);
      }
      var geoChanged = ['latitude', 'longitude', 'heading', 'altitude_masl'].some(function (f) { return f in fields; });
      // Re-sincronizar: marcadores, tarjeta, salud; recargar el 360 si cambiaron las flechas
      return S.sync({ refreshHotspots: geoChanged && uuid === S.activeSceneUuid }).then(function () {
        if (opts.refreshInspector && uuid === S.activeSceneUuid) refreshInspector();
        updateStepper();
        return data;
      });
    }).catch(function (err) {
      setSyncPill('error');
      if (opts.fromInspector) noteState('error');
      snack('⚠️ ' + err.message);
      throw err;
    });
  }

  function updateInspectorHeader(sc) {
    if (!sc) return;
    var title = $('.inspector-title');
    if (title) title.textContent = sc.title;
    var chip = $('.inspector-alt-chip');
    if (chip) {
      chip.textContent = sc.altitude_masl ? '⛰️ ' + sc.altitude_masl + ' m' : 'Sin altitud';
      chip.classList.toggle('is-empty', !sc.altitude_masl);
    }
    var alt = $('#insp-alt');
    if (alt && document.activeElement !== alt && sc.altitude_masl != null) alt.value = sc.altitude_masl;
  }

  function setSyncPill(state) { if (window.setStudioSyncStatus) window.setStudioSyncStatus(state); }

  document.addEventListener('input', function (evt) {
    if (evt.target.matches && evt.target.matches('#scene-inspector-form [data-autosave]')) queueField(evt.target);
  });
  document.addEventListener('change', function (evt) {
    var t = evt.target;
    if (t.matches && t.matches('#scene-inspector-form [data-autosubmit]') && t.files && t.files.length) {
      flushSaves();
      htmx.trigger(t.closest('form'), 'submit');
    }
  });
  document.addEventListener('keydown', function (evt) {
    // Enter en un campo de una línea guarda al instante en vez de enviar el formulario
    if (evt.key === 'Enter' && evt.target.matches && evt.target.matches('#scene-inspector-form input[data-autosave]')) {
      evt.preventDefault();
      flushSaves();
      evt.target.blur();
    }
  });
  document.addEventListener('focusout', function (evt) {
    if (evt.target.matches && evt.target.matches('#scene-inspector-form [data-autosave]')) flushSaves();
  });

  // Con autoguardado ya no hace falta preguntar: se guarda lo pendiente y se continúa
  window.confirmDiscardStudioChanges = function () {
    flushSaves();
    return true;
  };
  window.addEventListener('pagehide', function () { flushSaves(true); flushPendingDeletes(true); });

  // ------------------------------------------------------------------
  // Puntos (hotspots): mirar, borrar con deshacer, arrastrar
  // ------------------------------------------------------------------
  function findHotspot(uuid) {
    for (var i = 0; i < S.scenes.length; i++) {
      var hs = (S.scenes[i].hotspots || []).find(function (h) { return h.uuid === uuid; });
      if (hs) return { scene: S.scenes[i], hotspot: hs };
    }
    return null;
  }

  function lookAtHotspot(uuid) {
    var found = findHotspot(uuid);
    if (!found || !S.viewer) return;
    try { S.viewer.lookAt(found.hotspot.pitch, found.hotspot.yaw, S.viewer.getHfov(), 700); } catch (_) {}
  }

  var pendingDeletes = {};   // uuid → { timer, url }

  function deleteHotspot(btn) {
    var row = btn.closest('[data-hotspot-row]');
    if (!row) return;
    var uuid = row.getAttribute('data-hotspot-row');
    var url = row.getAttribute('data-delete-url');
    var found = findHotspot(uuid);
    row.classList.add('is-removing');
    setTimeout(function () { row.style.display = 'none'; }, 200);
    try { if (S.viewer) S.viewer.removeHotSpot(uuid); } catch (_) {}

    var entry = { url: url, timer: null, row: row };
    entry.timer = setTimeout(function () { commitDelete(uuid); }, 6000);
    pendingDeletes[uuid] = entry;

    var undoFn = function () {
      var p = pendingDeletes[uuid];
      if (!p) return;
      clearTimeout(p.timer);
      delete pendingDeletes[uuid];
      p.row.style.display = '';
      requestAnimationFrame(function () { p.row.classList.remove('is-removing'); });
      S.reloadPanorama(true);
    };
    pushUndo('borrar punto', undoFn);
    snack('Punto «' + (found ? found.hotspot.title : '') + '» eliminado', undoFn, 6000);
  }

  function commitDelete(uuid, keepalive) {
    var p = pendingDeletes[uuid];
    if (!p) return Promise.resolve();
    clearTimeout(p.timer);
    delete pendingDeletes[uuid];
    return api(p.url, { keepalive: keepalive }).then(function () {
      if (!keepalive) return S.sync({}).then(function () { refreshInspector(); updateStepper(); });
    }).catch(function (e) { snack('⚠️ No se pudo eliminar el punto: ' + e.message); });
  }
  function flushPendingDeletes(keepalive) {
    Object.keys(pendingDeletes).forEach(function (uuid) { commitDelete(uuid, keepalive); });
  }

  // Arrastrar puntos dentro del 360
  var drag = null;
  var suppressClickUntil = 0;
  var panoEl = $('#panorama-viewer');

  function hotspotConfig(uuid) {
    var v = S.viewer;
    if (!v) return null;
    var hs = (v.getConfig().hotSpots || []).find(function (h) { return h.id === uuid; });
    return hs || null;
  }

  if (panoEl) {
    panoEl.addEventListener('mousedown', function (evt) {
      if (evt.button !== 0 || calibrating) return;
      var hsDiv = evt.target.closest && evt.target.closest('[data-hotspot-uuid]');
      if (!hsDiv || !S.viewer) return;
      // Evitar que el visor gire mientras se arrastra el punto
      evt.stopPropagation();
      evt.preventDefault();
      drag = { uuid: hsDiv.getAttribute('data-hotspot-uuid'), div: hsDiv, x: evt.clientX, y: evt.clientY, moved: false, raf: 0, last: null };
      var cfg = hotspotConfig(drag.uuid);
      drag.orig = cfg ? { yaw: cfg.yaw, pitch: cfg.pitch } : null;
    }, true);

    window.addEventListener('mousemove', function (evt) {
      if (!drag) return;
      if (!drag.moved && Math.hypot(evt.clientX - drag.x, evt.clientY - drag.y) < 5) return;
      drag.moved = true;
      drag.div.classList.add('is-dragging');
      drag.last = evt;
      if (drag.raf) return;
      drag.raf = requestAnimationFrame(function () {
        drag.raf = 0;
        var v = S.viewer, cfg = hotspotConfig(drag.uuid);
        if (!v || !cfg || !drag.last) return;
        var c = v.mouseEventToCoords(drag.last);
        if (!c) return;
        cfg.pitch = c[0];
        cfg.yaw = c[1];
        v.setPitch(v.getPitch(), false);  // fuerza el redibujado de los puntos
      });
    });

    window.addEventListener('mouseup', function () {
      if (!drag) return;
      var d = drag;
      drag = null;
      d.div.classList.remove('is-dragging');
      if (!d.moved || !d.orig) return;
      suppressClickUntil = Date.now() + 400;
      var cfg = hotspotConfig(d.uuid);
      if (!cfg) return;
      var to = { yaw: +cfg.yaw.toFixed(2), pitch: +cfg.pitch.toFixed(2) };
      saveHotspotPosition(d.uuid, to, d.orig, true);
    });

    // El clic que sigue a un arrastre no debe abrir el punto
    panoEl.addEventListener('click', function (evt) {
      if (Date.now() < suppressClickUntil) { evt.stopPropagation(); evt.preventDefault(); }
    }, true);
  }

  function saveHotspotPosition(uuid, to, from, withUndo) {
    var found = findHotspot(uuid);
    if (found) { found.hotspot.yaw = to.yaw; found.hotspot.pitch = to.pitch; }
    return api('hotspot/' + uuid + '/patch/', { json: to }).then(function () {
      if (!withUndo) return;
      var undoFn = function () {
        var cfg = hotspotConfig(uuid);
        if (cfg) { cfg.yaw = from.yaw; cfg.pitch = from.pitch; if (S.viewer) S.viewer.setPitch(S.viewer.getPitch(), false); }
        return saveHotspotPosition(uuid, from, to, false);
      };
      pushUndo('mover punto', undoFn);
      snack('Punto movido', undoFn, 5000);
    }).catch(function (e) { snack('⚠️ No se pudo mover el punto: ' + e.message); });
  }

  // ------------------------------------------------------------------
  // Menú contextual: clic en el 360 para añadir algo justo ahí
  // ------------------------------------------------------------------
  var menu = null, menuPin = null;
  var down = null;

  function placementModeActive() {
    var banner = $('#placement-hud-banner');
    return banner && banner.style.display === 'flex';
  }

  if (panoEl) {
    panoEl.addEventListener('mousedown', function (evt) {
      down = { x: evt.clientX, y: evt.clientY, t: Date.now(), onHotspot: !!(evt.target.closest && evt.target.closest('[data-hotspot-uuid], .pnlm-controls-container, .pnlm-compass')) };
    });
    panoEl.addEventListener('mouseup', function (evt) {
      if (!down || evt.button !== 0) return;
      var d = down;
      down = null;
      if (d.onHotspot || calibrating || placementModeActive() || !S.viewer || !S.activeSceneUuid) return;
      if (Math.hypot(evt.clientX - d.x, evt.clientY - d.y) > 5 || Date.now() - d.t > 450) return;
      var c = S.viewer.mouseEventToCoords(evt);
      if (c) openContextMenu(evt.clientX, evt.clientY, c[0], c[1]);
    });
  }

  function suggestTarget(yaw) {
    var src = S.activeScene;
    if (!src) return null;
    var others = S.scenes.filter(function (s) { return s.uuid !== src.uuid; });
    if (!others.length) return null;
    if (hasGps(src)) {
      var viewBearing = norm360(yaw + (src.heading || 0));
      var best = null;
      others.forEach(function (o) {
        if (!hasGps(o)) return;
        var diff = Math.abs(norm180(bearing(+src.latitude, +src.longitude, +o.latitude, +o.longitude) - viewBearing));
        if (!best || diff < best.diff) best = { scene: o, diff: diff };
      });
      if (best && best.diff < 50) return best.scene;
    }
    return others.find(function (o) { return o.sequence === src.sequence + 1; }) || others[0];
  }

  function openContextMenu(x, y, pitch, yaw) {
    closeContextMenu();
    var target = suggestTarget(yaw);
    menu = el('div', 'pano-context-menu');
    menu.setAttribute('role', 'menu');
    var items = [
      { type: 'navigation', icon: '➔', label: 'Enlace a otra parada', sub: target ? 'Sugerida: ' + target.sequence + '. ' + target.title : 'Necesitas al menos 2 paradas', disabled: !target },
      { type: 'photo_poi', icon: '📷', label: 'Foto de un lugar', sub: 'Muestra una foto al tocarlo' },
      { type: 'information', icon: 'ℹ️', label: 'Información', sub: 'Un dato o historia del lugar' },
      { type: 'warning', icon: '⚠️', label: 'Advertencia', sub: 'Peligro o precaución' },
      { type: 'audio_guide', icon: '🎧', label: 'Audioguía', sub: 'Un relato para escuchar' }
    ];
    menu.innerHTML = '<div class="pcm-title">Añadir aquí</div>';
    items.forEach(function (it) {
      var b = el('button', null, '<span class="pcm-icon">' + it.icon + '</span><span>' + esc(it.label) + '<span class="pcm-sub">' + esc(it.sub) + '</span></span>');
      b.type = 'button';
      b.setAttribute('role', 'menuitem');
      if (it.disabled) { b.disabled = true; b.style.opacity = .45; }
      b.onclick = function () { closeContextMenu(); addHotspotHere(it.type, pitch, yaw, target); };
      menu.appendChild(b);
    });
    menu.appendChild(el('hr'));
    var view = el('button', null, '<span class="pcm-icon">👀</span><span>Mirar aquí al entrar<span class="pcm-sub">Vista inicial de esta parada</span></span>');
    view.type = 'button';
    view.onclick = function () {
      closeContextMenu();
      S.viewer.lookAt(pitch, yaw, S.viewer.getHfov(), 500);
      setTimeout(function () { window.setCurrentViewAsInitialHeading(); }, 550);
    };
    menu.appendChild(view);
    document.body.appendChild(menu);

    menuPin = el('div', 'pano-click-pin');
    menuPin.style.left = x + 'px';
    menuPin.style.top = y + 'px';
    document.body.appendChild(menuPin);

    var r = menu.getBoundingClientRect();
    var left = Math.min(x + 12, window.innerWidth - r.width - 12);
    var top = Math.min(y + 12, window.innerHeight - r.height - 12);
    menu.style.left = Math.max(12, left) + 'px';
    menu.style.top = Math.max(12, top) + 'px';
    var first = menu.querySelector('button:not([disabled])');
    if (first) first.focus();
  }
  function closeContextMenu() {
    if (menu) { menu.remove(); menu = null; }
    if (menuPin) { menuPin.remove(); menuPin = null; }
  }
  document.addEventListener('mousedown', function (evt) { if (menu && !menu.contains(evt.target)) closeContextMenu(); });
  window.addEventListener('resize', closeContextMenu);

  function refreshTargetOptions() {
    var select = $('#target-scene-group select[name="target_scene_uuid"]');
    if (!select) return null;
    var current = S.activeSceneUuid;
    select.innerHTML = S.scenes.filter(function (s) { return s.uuid !== current; }).map(function (s) {
      return '<option value="' + esc(s.uuid) + '">' + esc(s.sequence + '. ' + s.title) + '</option>';
    }).join('');
    return select;
  }

  function addHotspotHere(type, pitch, yaw, target) {
    window.openHotspotModal(pitch, yaw, type);
    var titleInput = $('#hotspot-title-input');
    if (type === 'navigation') {
      var select = refreshTargetOptions();
      if (select && target) select.value = target.uuid;
      var fill = function () {
        var t = scene(select.value);
        if (!t) return;
        if (titleInput) titleInput.value = 'Ir a ' + t.title;
        var src = S.activeScene;
        var ty = $('#target-yaw-input');
        if (ty && src && hasGps(src) && hasGps(t)) {
          ty.value = norm180(bearing(+src.latitude, +src.longitude, +t.latitude, +t.longitude) - (t.heading || 0)).toFixed(1);
        }
      };
      if (select) { select.onchange = fill; fill(); }
    } else if (titleInput && !titleInput.value) {
      titleInput.value = '';
    }
    if (titleInput) setTimeout(function () { titleInput.focus(); titleInput.select(); }, 50);
  }

  // ------------------------------------------------------------------
  // Cono de visión en el mapa
  // ------------------------------------------------------------------
  var cone = null, coneLast = '';
  function updateCone() {
    requestAnimationFrame(updateCone);
    var map = S.map, v = S.viewer, sc = S.activeScene;
    if (!map || typeof L === 'undefined') return;
    if (!v || !sc || !hasGps(sc) || !v.isLoaded || !v.isLoaded()) {
      if (cone) { map.removeLayer(cone); cone = null; coneLast = ''; }
      return;
    }
    var yaw, hfov;
    try { yaw = v.getYaw(); hfov = v.getHfov(); } catch (_) { return; }
    var zoom = map.getZoom();
    var key = sc.uuid + '|' + yaw.toFixed(1) + '|' + hfov.toFixed(1) + '|' + zoom + '|' + (sc.heading || 0);
    if (key === coneLast) return;
    coneLast = key;
    var lat = +sc.latitude, lng = +sc.longitude;
    var brg = norm360(yaw + (sc.heading || 0));
    var radius = 70 * Math.pow(2, 16 - zoom);  // ~70 px en pantalla
    var pts = [[lat, lng]];
    for (var a = -hfov / 2; a <= hfov / 2 + 0.01; a += hfov / 16) pts.push(destination(lat, lng, brg + a, radius));
    pts.push([lat, lng]);
    if (!cone) {
      cone = L.polygon(pts, { color: '#1a73e8', weight: 1.5, fillColor: '#4285f4', fillOpacity: 0.28, interactive: false, className: 'view-cone' }).addTo(map);
    } else {
      cone.setLatLngs(pts);
    }
  }
  requestAnimationFrame(updateCone);

  // ------------------------------------------------------------------
  // Calibración visual del norte
  // ------------------------------------------------------------------
  var calibrating = false, calibBanner = null, calibCross = null, calibLine = null;

  function startNorthCalibration() {
    var sc = S.activeScene;
    if (!sc) { snack('Elige primero una parada'); return; }
    if (!hasGps(sc)) { snack('Esta parada no tiene ubicación: haz clic en el mapa para ubicarla primero'); return; }
    if (!S.viewer) return;
    var mapPanel = $('#map-panel'), panoPanel = $('#pano-panel');
    if (mapPanel.style.display === 'none' || panoPanel.style.display === 'none') window.setViewMode('split');
    stopNorthCalibration();
    calibrating = true;
    mapPanel.classList.add('is-calibrating');
    calibBanner = el('div', 'calib-banner',
      '<span>🧭 <b>1.</b> Gira el 360° hasta tener en el centro algo que reconozcas (un cerro, la laguna, un camino). ' +
      '<b>2.</b> Haz clic en ese mismo lugar en el mapa.</span>');
    var cancel = el('button', 'sp-btn', 'Cancelar');
    cancel.type = 'button';
    cancel.onclick = stopNorthCalibration;
    calibBanner.appendChild(cancel);
    panoPanel.appendChild(calibBanner);
    calibCross = el('div', 'calib-crosshair');
    panoPanel.appendChild(calibCross);
    if (S.map) S.map.flyTo([+sc.latitude, +sc.longitude], Math.max(S.map.getZoom(), 15), { duration: .8 });
  }

  function stopNorthCalibration() {
    calibrating = false;
    var mapPanel = $('#map-panel');
    if (mapPanel) mapPanel.classList.remove('is-calibrating');
    if (calibBanner) { calibBanner.remove(); calibBanner = null; }
    if (calibCross) { calibCross.remove(); calibCross = null; }
    if (calibLine && S.map) { S.map.removeLayer(calibLine); calibLine = null; }
  }

  function onCalibrationMove(e) {
    if (!calibrating || !S.map) return;
    var sc = S.activeScene;
    if (!sc || !hasGps(sc)) return;
    var pts = [[+sc.latitude, +sc.longitude], [e.latlng.lat, e.latlng.lng]];
    if (!calibLine) calibLine = L.polyline(pts, { color: '#fbbc04', weight: 3, dashArray: '6 6', interactive: false }).addTo(S.map);
    else calibLine.setLatLngs(pts);
  }

  function finishCalibration(latlng) {
    var sc = S.activeScene, v = S.viewer;
    stopNorthCalibration();
    if (!sc || !v) return;
    var brg = bearing(+sc.latitude, +sc.longitude, latlng.lat, latlng.lng);
    var heading = +norm360(brg - v.getYaw()).toFixed(1);
    saveScene(sc.uuid, { heading: heading }, { label: 'calibrar norte', refreshInspector: true, noUndo: true }).then(function (data) {
      var prev = data.previous && data.previous.heading != null ? data.previous.heading : 0;
      var undoFn = function () {
        return saveScene(sc.uuid, { heading: prev }, { noUndo: true, refreshInspector: true });
      };
      pushUndo('calibrar norte', undoFn);
      snack('🧭 Norte calibrado: las flechas ahora apuntan a las paradas reales', undoFn, 7000);
    });
  }

  // ------------------------------------------------------------------
  // Clic en el mapa: calibrar o ubicar una parada sin GPS
  // ------------------------------------------------------------------
  function onMapClick(e) {
    if (calibrating) { finishCalibration(e.latlng); return true; }
    var sc = S.activeScene;
    if (sc && !hasGps(sc)) {
      var lat = +e.latlng.lat.toFixed(6), lng = +e.latlng.lng.toFixed(6);
      saveScene(sc.uuid, { latitude: lat, longitude: lng }, { noUndo: true, refreshInspector: true }).then(function () {
        var undoFn = function () { return saveScene(sc.uuid, { latitude: null, longitude: null }, { noUndo: true, refreshInspector: true }); };
        pushUndo('ubicar parada', undoFn);
        snack('📍 «' + sc.title + '» ubicada en el mapa', undoFn);
      });
      return true;
    }
    return false;
  }

  function attachMapListeners() {
    if (!S.map) { setTimeout(attachMapListeners, 200); return; }
    S.map.on('mousemove', onCalibrationMove);
  }
  attachMapListeners();

  // ------------------------------------------------------------------
  // Lista de paradas: arrastrar para reordenar + herramientas
  // ------------------------------------------------------------------
  var dragCard = null;

  function decorateList() {
    var container = $('#scenes-list-container');
    if (!container) return;
    $all('.scene-card', container).forEach(function (card) {
      card.setAttribute('draggable', 'true');
      var sc = scene(card.getAttribute('data-uuid'));
      var meta = $('.scene-meta', card);
      if (sc && meta && !hasGps(sc) && !meta.querySelector('.no-gps')) {
        meta.insertAdjacentHTML('beforeend', ' • <span class="no-gps">Sin ubicar</span>');
      }
    });
    if (!$('.sp-list-tools')) {
      var tools = el('div', 'sp-list-tools');
      var up = el('button', 'sp-btn sp-btn-primary', '⬆ Subir fotos 360°');
      up.type = 'button';
      up.setAttribute('data-tip-desc', 'Sube varias fotos a la vez: se ubican solas con su GPS');
      up.onclick = pickPhotos;
      var order = el('button', 'sp-btn', '↕ Ordenar por sendero');
      order.type = 'button';
      order.setAttribute('data-tip-desc', 'Ordena las paradas según su posición a lo largo del GPX');
      order.onclick = autoOrder;
      tools.appendChild(up);
      tools.appendChild(order);
      container.parentNode.insertBefore(tools, container);
    }
  }

  document.addEventListener('dragstart', function (evt) {
    var card = evt.target.closest && evt.target.closest('.scene-card');
    if (!card) return;
    dragCard = card;
    card.classList.add('is-drag-source');
    evt.dataTransfer.effectAllowed = 'move';
    evt.dataTransfer.setData('text/x-scene', card.getAttribute('data-uuid'));
  });
  document.addEventListener('dragend', function () {
    if (dragCard) dragCard.classList.remove('is-drag-source');
    $all('.scene-card.drop-before, .scene-card.drop-after').forEach(function (c) { c.classList.remove('drop-before', 'drop-after'); });
    dragCard = null;
  });
  document.addEventListener('dragover', function (evt) {
    if (!dragCard) return;
    var card = evt.target.closest && evt.target.closest('.scene-card');
    $all('.scene-card.drop-before, .scene-card.drop-after').forEach(function (c) { c.classList.remove('drop-before', 'drop-after'); });
    if (!card || card === dragCard) return;
    evt.preventDefault();
    var r = card.getBoundingClientRect();
    card.classList.add(evt.clientY < r.top + r.height / 2 ? 'drop-before' : 'drop-after');
  });
  document.addEventListener('drop', function (evt) {
    if (!dragCard) return;
    var card = evt.target.closest && evt.target.closest('.scene-card');
    if (!card || card === dragCard) return;
    evt.preventDefault();
    var before = card.classList.contains('drop-before');
    var previous = $all('.scene-card').map(function (c) { return c.getAttribute('data-uuid'); });
    card.parentNode.insertBefore(dragCard, before ? card : card.nextSibling);
    var order = $all('.scene-card').map(function (c) { return c.getAttribute('data-uuid'); });
    saveOrder(order, previous, 'Orden de las paradas actualizado');
  });

  function saveOrder(order, previous, message) {
    return api('reorder/', { json: { order: order } }).then(function () {
      return Promise.all([refreshList(), S.sync({})]);
    }).then(function () {
      if (!previous) return;
      var undoFn = function () { return saveOrder(previous, null); };
      pushUndo('reordenar paradas', undoFn);
      snack(message, undoFn);
      updateStepper();
    }).catch(function (e) { snack('⚠️ ' + e.message); refreshList(); });
  }

  function autoOrder() {
    api('auto-order/', { json: {} }).then(function (data) {
      return Promise.all([refreshList(), S.sync({})]).then(function () {
        if (!data.changed) { snack('Las paradas ya siguen el orden del sendero 👍'); return; }
        var undoFn = function () { return saveOrder(data.previous, null); };
        pushUndo('ordenar por sendero', undoFn);
        snack('Paradas ordenadas siguiendo el sendero', undoFn);
      });
    }).catch(function (e) { snack('⚠️ ' + e.message); });
  }

  // ------------------------------------------------------------------
  // Subida masiva de fotos 360 y GPX (botón o arrastrando archivos)
  // ------------------------------------------------------------------
  var photoInput = el('input');
  photoInput.type = 'file';
  photoInput.accept = 'image/jpeg,image/png,image/webp';
  photoInput.multiple = true;
  photoInput.style.display = 'none';
  photoInput.onchange = function () { uploadPhotos(Array.prototype.slice.call(photoInput.files)); photoInput.value = ''; };
  document.body.appendChild(photoInput);
  function pickPhotos() { photoInput.click(); }

  function uploadPhotos(files, latlng) {
    files = files.filter(function (f) { return /^image\//.test(f.type); });
    if (!files.length) { snack('Suelta imágenes 360° (JPG, PNG o WebP)'); return; }
    var panel = el('div', 'sp-upload-panel',
      '<div class="sp-upload-head">Subiendo fotos 360° (0/' + files.length + ')</div>' +
      '<div class="sp-upload-bar"><span style="width:0%"></span></div><ul class="sp-upload-list"></ul>');
    document.body.appendChild(panel);
    var list = $('.sp-upload-list', panel), head = $('.sp-upload-head', panel), bar = $('.sp-upload-bar > span', panel);
    var rows = files.map(function (f) {
      var li = el('li', null, '<span class="name"></span><span class="state">En espera</span>');
      $('.name', li).textContent = f.name;
      list.appendChild(li);
      return li;
    });
    var created = [], noGps = 0, done = 0;
    var chain = Promise.resolve();
    files.forEach(function (file, i) {
      chain = chain.then(function () {
        $('.state', rows[i]).textContent = 'Subiendo…';
        var form = new FormData();
        form.append('panorama_image', file);
        if (latlng && files.length === 1) {
          form.append('latitude', latlng.lat.toFixed(6));
          form.append('longitude', latlng.lng.toFixed(6));
        }
        return api('upload-scene/', { form: form }).then(function (data) {
          created.push(data.scene);
          if (!data.has_gps) noGps++;
          rows[i].classList.add('is-done');
          $('.state', rows[i]).textContent = data.has_gps ? '✓ Ubicada' : '✓ Sin GPS';
        }).catch(function (e) {
          rows[i].classList.add('is-error');
          $('.state', rows[i]).textContent = '✕ ' + e.message;
        }).then(function () {
          done++;
          head.textContent = 'Subiendo fotos 360° (' + done + '/' + files.length + ')';
          bar.style.width = Math.round(done / files.length * 100) + '%';
        });
      });
    });
    chain.then(function () {
      if (!created.length) { head.textContent = 'No se pudo subir ninguna foto'; return null; }
      head.textContent = '✓ ' + created.length + (created.length === 1 ? ' parada creada' : ' paradas creadas');
      var hasTrack = trackHasCoords();
      return (hasTrack ? api('auto-order/', { json: {} }).catch(function () {}) : Promise.resolve()).then(function () {
        return Promise.all([refreshList(), S.sync({})]);
      }).then(function () {
        S.openScene(created[0].uuid);
        var msg = created.length + (created.length === 1 ? ' parada creada' : ' paradas creadas');
        if (hasTrack) msg += ' y ordenadas por el sendero';
        if (noGps) msg += '. ' + noGps + ' sin GPS: selecciónala y haz clic en el mapa para ubicarla';
        snack(msg, null, 9000);
        updateStepper();
      });
    }).then(function () { setTimeout(function () { panel.remove(); }, 2500); });
  }

  function uploadGpx(file) {
    var form = new FormData();
    form.append('gpx_file', file);
    snack('Subiendo sendero GPX…', null, 3000);
    return fetch(BASE + 'upload-gpx/', { method: 'POST', credentials: 'same-origin', headers: { 'X-CSRFToken': S.csrfToken }, body: form })
      .then(function (res) { if (!res.ok) throw new Error('Error ' + res.status); return res.text(); })
      .then(function (html) {
        var container = $('#scenes-list-container');
        if (container) { container.innerHTML = html; htmx.process(container); decorateList(); }
        return S.sync({});
      })
      .then(function () {
        snack('🗺️ Sendero cargado. Ahora sube las fotos 360° de cada parada.');
        if (S.map && S.geojsonTrack) {
          try { S.map.fitBounds(L.geoJSON(S.geojsonTrack).getBounds(), { padding: [40, 40] }); } catch (_) {}
        }
        updateStepper();
      })
      .catch(function (e) { snack('⚠️ No se pudo leer el GPX: ' + e.message); });
  }

  // Zonas para soltar
  function addDropOverlay(panel, html) {
    if (!panel) return null;
    var ov = el('div', 'sp-drop-overlay', html);
    panel.appendChild(ov);
    return ov;
  }
  var mapPanel = $('#map-panel'), panoPanel = $('#pano-panel'), listPanel = $('#scenes-list-container');
  var mapDrop = addDropOverlay(mapPanel, '<span class="sp-drop-icon">📍</span>Suelta aquí<small>Una foto 360° se ubica donde la sueltes · un archivo .gpx carga el sendero</small>');
  var panoDrop = addDropOverlay(panoPanel, '<span class="sp-drop-icon">📸</span>Suelta tus fotos 360°<small>Se crea una parada por foto y se ubican solas con su GPS</small>');
  if (listPanel) listPanel.style.position = 'relative';
  var listDrop = addDropOverlay(listPanel, '<span class="sp-drop-icon">📸</span>Suelta las fotos<small>Una parada por foto</small>');

  var fileDragDepth = 0;
  function isFileDrag(evt) { return evt.dataTransfer && Array.prototype.indexOf.call(evt.dataTransfer.types || [], 'Files') >= 0; }
  window.addEventListener('dragenter', function (evt) { if (!isFileDrag(evt)) return; fileDragDepth++; document.body.classList.add('sp-dragging-files'); });
  window.addEventListener('dragleave', function (evt) { if (!isFileDrag(evt)) return; fileDragDepth = Math.max(0, fileDragDepth - 1); if (!fileDragDepth) document.body.classList.remove('sp-dragging-files'); });
  window.addEventListener('dragover', function (evt) {
    if (!isFileDrag(evt)) return;
    evt.preventDefault();
    [mapDrop, panoDrop, listDrop].forEach(function (ov) {
      if (!ov) return;
      var r = ov.parentNode.getBoundingClientRect();
      ov.classList.toggle('is-hot', evt.clientX >= r.left && evt.clientX <= r.right && evt.clientY >= r.top && evt.clientY <= r.bottom);
    });
  });
  window.addEventListener('drop', function (evt) {
    if (!isFileDrag(evt)) return;
    evt.preventDefault();
    fileDragDepth = 0;
    document.body.classList.remove('sp-dragging-files');
    var files = Array.prototype.slice.call(evt.dataTransfer.files || []);
    var gpx = files.find(function (f) { return /\.gpx$/i.test(f.name); });
    if (gpx) { uploadGpx(gpx); return; }
    var latlng = null;
    if (mapPanel && S.map && mapPanel.contains(evt.target)) latlng = S.map.mouseEventToLatLng(evt);
    uploadPhotos(files, latlng);
  });

  // ------------------------------------------------------------------
  // Estados vacíos
  // ------------------------------------------------------------------
  function trackHasCoords() {
    var t = S.geojsonTrack;
    if (!t) return false;
    var g = t.type === 'Feature' ? t.geometry : (t.type === 'FeatureCollection' ? (t.features[0] || {}).geometry : t);
    return !!(g && g.coordinates && g.coordinates.length);
  }

  var mapEmpty = null, panoEmpty = null;
  function emptyCard(emoji, title, text, actions) {
    var wrap = el('div', 'sp-empty-state');
    var card = el('div', 'sp-empty-card', '<div class="sp-empty-emoji">' + emoji + '</div><h4>' + esc(title) + '</h4><p>' + esc(text) + '</p>');
    var row = el('div', 'sp-actions');
    row.style.cssText = 'display:flex;gap:8px;justify-content:center;flex-wrap:wrap;';
    actions.forEach(function (a) {
      var b = el('button', 'sp-btn' + (a.primary ? ' sp-btn-primary' : ''), esc(a.label));
      b.type = 'button';
      b.onclick = a.onClick;
      row.appendChild(b);
    });
    card.appendChild(row);
    wrap.appendChild(card);
    return wrap;
  }
  function updateEmptyStates() {
    var noTrack = !trackHasCoords();
    if (noTrack && !mapEmpty && mapPanel) {
      mapEmpty = emptyCard('🗺️', 'Empieza por el sendero', 'Arrastra aquí el archivo .gpx de la ruta (de tu reloj o app de trekking) o súbelo con el botón.', [
        { label: 'Subir GPX', primary: true, onClick: function () { window.openGpxModal(); } },
        { label: 'Ya lo haré luego', onClick: function () { if (mapEmpty) { mapEmpty.remove(); mapEmpty = 'dismissed'; } } }
      ]);
      mapPanel.appendChild(mapEmpty);
    } else if (!noTrack && mapEmpty && mapEmpty !== 'dismissed') {
      mapEmpty.remove(); mapEmpty = null;
    }
    var noScenes = !S.scenes.length;
    if (noScenes && !panoEmpty && panoPanel) {
      panoEmpty = emptyCard('📸', 'Sube tus fotos 360°', 'Arrastra aquí todas las fotos 360° de la ruta. Cada foto será una parada y se ubicará sola si tiene GPS.', [
        { label: 'Elegir fotos', primary: true, onClick: pickPhotos }
      ]);
      panoPanel.appendChild(panoEmpty);
    } else if (!noScenes && panoEmpty) {
      panoEmpty.remove(); panoEmpty = null;
    }
  }

  // ------------------------------------------------------------------
  // Asistente por pasos
  // ------------------------------------------------------------------
  var health = null;
  var stepper = el('div', 'studio-stepper');
  stepper.setAttribute('role', 'navigation');
  stepper.setAttribute('aria-label', 'Pasos para crear la ruta 360°');
  var topBar = $('.google-top-bar');
  if (topBar) topBar.parentNode.insertBefore(stepper, topBar.nextSibling);

  function issues(codes) {
    if (!health) return [];
    return health.issues.filter(function (i) { return codes.indexOf(i.code) >= 0; });
  }
  function isPublished() {
    var btn = $('#studio-publish-btn');
    return btn && btn.getAttribute('data-published') === 'true';
  }

  function computeSteps() {
    var scenes = S.scenes;
    var firstNoGps = scenes.find(function (s) { return !hasGps(s); });
    var firstNoNorth = scenes.find(function (s) { return hasGps(s) && !s.heading; });
    var linkIssues = issues(['nav_without_target', 'nav_to_self', 'nav_to_inactive', 'unreachable', 'dead_end']);
    return [
      {
        key: 'gpx', label: 'Sendero', done: trackHasCoords(),
        title: '1. Carga el sendero (GPX)',
        text: 'El GPX dibuja la ruta en el mapa y aporta distancia, desnivel y altitudes. Puedes arrastrar el archivo .gpx al mapa.',
        actions: [{ label: 'Subir GPX', primary: true, run: function () { window.openGpxModal(); } }]
      },
      {
        key: 'photos', label: 'Fotos 360°', done: scenes.length > 0 && !issues(['missing_panorama']).length,
        title: '2. Sube las fotos 360°',
        text: 'Cada foto 360° es una parada del recorrido. Súbelas todas a la vez: si tienen GPS se ubican y ordenan solas.',
        actions: [{ label: 'Subir fotos 360°', primary: true, run: pickPhotos }]
      },
      {
        key: 'place', label: 'Ubicar', done: scenes.length > 0 && !firstNoGps,
        title: '3. Ubica cada parada en el mapa',
        text: firstNoGps
          ? '«' + firstNoGps.title + '» no tiene ubicación. Selecciónala y haz clic en el mapa donde se tomó la foto. También puedes arrastrar los marcadores.'
          : 'Todas las paradas están en el mapa. Arrastra un marcador si alguno quedó mal ubicado.',
        actions: firstNoGps
          ? [{ label: 'Ubicar «' + firstNoGps.title + '»', primary: true, run: function () { S.openScene(firstNoGps.uuid); snack('Ahora haz clic en el mapa donde se tomó esta foto'); } }]
          : [{ label: 'Ordenar por sendero', run: autoOrder }]
      },
      {
        key: 'orient', label: 'Orientar', done: scenes.length > 0 && !firstNoNorth && !firstNoGps,
        title: '4. Orienta cada foto con el mapa',
        text: firstNoNorth
          ? 'Alinea el 360° con el mapa para que las flechas apunten a la parada real. Solo hay que mirar algo reconocible y tocarlo en el mapa.'
          : 'Todas las fotos están orientadas. El cono azul del mapa muestra hacia dónde miras.',
        actions: firstNoNorth
          ? [{ label: 'Orientar «' + firstNoNorth.title + '»', primary: true, run: function () { if (S.openScene(firstNoNorth.uuid) !== false) setTimeout(startNorthCalibration, 600); } }]
          : []
      },
      {
        key: 'link', label: 'Enlazar', done: scenes.length > 1 ? !linkIssues.length : scenes.length === 1,
        title: '5. Conecta las paradas',
        text: linkIssues.length
          ? 'Hay ' + linkIssues.length + ' problema(s) de navegación. «Enlazar automáticamente» conecta cada parada con la siguiente y la anterior, con flechas orientadas por GPS.'
          : 'Las paradas están conectadas: el visitante puede recorrer toda la ruta.',
        actions: [{ label: 'Enlazar automáticamente', primary: !!linkIssues.length, run: autoLink }]
      },
      {
        key: 'publish', label: 'Publicar', done: isPublished() && !!health && health.errors === 0,
        title: '6. Revisa y publica',
        text: health && health.errors
          ? 'Hay ' + health.errors + ' error(es) que conviene corregir antes de publicar. Revisa la salud de la ruta.'
          : 'Mira cómo se ve en el celular y publícala para que aparezca en la app.',
        actions: [
          { label: 'Vista celular', run: openPhonePreview },
          { label: isPublished() ? 'Pasar a borrador' : 'Publicar', primary: !isPublished(), run: togglePublish }
        ]
      }
    ];
  }

  function updateStepper() {
    var steps = computeSteps();
    var doneCount = steps.filter(function (s) { return s.done; }).length;
    var current = steps.findIndex(function (s) { return !s.done; });
    var html = '<div class="stepper-progress" title="Pasos completados"><div class="stepper-progress-bar"><span style="width:' +
      Math.round(doneCount / steps.length * 100) + '%"></span></div>' + doneCount + ' de ' + steps.length + '</div><div class="stepper-steps">';
    steps.forEach(function (s, i) {
      var cls = s.done ? 'is-done' : (i === current ? 'is-current' : '');
      if (i > 0) html += '<span class="stepper-sep ' + (steps[i - 1].done ? 'is-done' : '') + '"></span>';
      html += '<button type="button" class="stepper-step ' + cls + '" data-step="' + i + '" aria-label="' + esc(s.title + (s.done ? ' (hecho)' : '')) + '">' +
        '<span class="step-num">' + (s.done ? '✓' : (i + 1)) + '</span>' + esc(s.label) + '</button>';
    });
    stepper.innerHTML = html + '</div>';
    stepper._steps = steps;
    if (stepper._wasComplete === false && doneCount === steps.length) celebrate('¡Ruta completa y publicada! 🎉');
    stepper._wasComplete = doneCount === steps.length;
    updateEmptyStates();
    decorateList();
  }

  var popover = null;
  function closePopover() { if (popover) { popover.remove(); popover = null; } }
  stepper.addEventListener('click', function (evt) {
    var btn = evt.target.closest('.stepper-step');
    if (!btn) return;
    var step = stepper._steps[+btn.getAttribute('data-step')];
    var wasSame = popover && popover._for === btn.getAttribute('data-step');
    closePopover();
    if (wasSame) return;
    popover = el('div', 'step-popover', '<h4>' + esc(step.title) + '</h4>' +
      '<div class="sp-status ' + (step.done ? 'is-done">✓ Listo' : 'is-todo">Pendiente') + '</div><p>' + esc(step.text) + '</p>');
    popover._for = btn.getAttribute('data-step');
    var actions = el('div', 'sp-actions');
    step.actions.forEach(function (a) {
      var b = el('button', 'sp-btn' + (a.primary ? ' sp-btn-primary' : ''), esc(a.label));
      b.type = 'button';
      b.onclick = function () { closePopover(); a.run(); };
      actions.appendChild(b);
    });
    popover.appendChild(actions);
    document.body.appendChild(popover);
    var r = btn.getBoundingClientRect();
    popover.style.top = (r.bottom + 8) + 'px';
    popover.style.left = Math.min(r.left, window.innerWidth - 336) + 'px';
  });
  document.addEventListener('mousedown', function (evt) {
    if (popover && !popover.contains(evt.target) && !stepper.contains(evt.target)) closePopover();
  });

  function loadHealth() {
    return api('health/', { method: 'GET' }).then(function (h) { health = h; updateStepper(); return h; }).catch(function () { updateStepper(); });
  }

  function autoLink() {
    snack('Conectando paradas…', null, 2500);
    fetch(BASE + 'auto-link/', { method: 'POST', credentials: 'same-origin', headers: { 'X-CSRFToken': S.csrfToken } })
      .then(function (res) { if (!res.ok) throw new Error('Error ' + res.status); return res.text(); })
      .then(function (html) {
        var container = $('#scenes-list-container');
        if (container) { container.innerHTML = html; htmx.process(container); }
        return S.sync({ refreshHotspots: true });
      })
      .then(function () { refreshInspector(); snack('🔗 Paradas conectadas con flechas orientadas por GPS'); })
      .catch(function (e) { snack('⚠️ ' + e.message); });
  }

  // ------------------------------------------------------------------
  // Publicar / borrador
  // ------------------------------------------------------------------
  function setPublishButton(published) {
    var btn = $('#studio-publish-btn');
    if (!btn) return;
    btn.setAttribute('data-published', published ? 'true' : 'false');
    btn.classList.toggle('is-published', published);
    btn.classList.toggle('btn-google-primary', !published);
    btn.innerHTML = published ? '✓ <span class="btn-label">Publicada</span>' : '🚀 <span class="btn-label">Publicar</span>';
    btn.setAttribute('data-tip', published ? 'Publicada' : 'Borrador');
    btn.setAttribute('data-tip-desc', published ? 'Visible en la app móvil. Pulsa para pasarla a borrador.' : 'No se ve en la app. Pulsa para publicarla.');
  }

  function togglePublish() {
    var publish = !isPublished();
    var go = function () {
      return api('publish/', { json: { published: publish } }).then(function (data) {
        setPublishButton(data.published);
        updateStepper();
        if (data.published) {
          if (health && !health.errors) celebrate('¡Ruta publicada en la app! 🎉');
          snack('🚀 Ruta publicada: ya aparece en la app móvil', function () { return api('publish/', { json: { published: false } }).then(function () { setPublishButton(false); updateStepper(); }); });
        } else {
          snack('Ruta en borrador: ya no aparece en la app móvil', function () { return api('publish/', { json: { published: true } }).then(function () { setPublishButton(true); updateStepper(); }); });
        }
      }).catch(function (e) { snack('⚠️ ' + e.message); });
    };
    if (publish && health && health.errors) {
      if (!window.confirm('La ruta tiene ' + health.errors + ' error(es) que afectarán a los visitantes.\n\n¿Publicarla de todos modos?')) {
        if (window.toggleHealthPanel) window.toggleHealthPanel(true);
        return;
      }
    } else if (!publish && !window.confirm('La ruta dejará de verse en la app móvil.\n\n¿Pasarla a borrador?')) {
      return;
    }
    go();
  }

  // ------------------------------------------------------------------
  // Vista previa en celular
  // ------------------------------------------------------------------
  var phone = null;
  function openPhonePreview() {
    if (!S.scenes.length) { snack('Sube al menos una foto 360° para ver la vista previa'); return; }
    closePhonePreview();
    phone = el('div', 'phone-preview-overlay',
      '<div class="phone-frame"><div class="phone-notch"></div><div class="phone-screen">' +
      '<div class="phone-viewer" id="phone-viewer"></div>' +
      '<div class="phone-topbar"><div class="pt-eyebrow">HUAGURUNCHO 360°</div><div class="pt-title"></div></div>' +
      '<div class="phone-bottombar"><button type="button" data-dir="-1" aria-label="Parada anterior">‹</button>' +
      '<span class="pb-label"></span><button type="button" data-dir="1" aria-label="Parada siguiente">›</button></div>' +
      '</div></div>' +
      '<div class="phone-side"><h3>Así lo verá el visitante</h3><p>Arrastra para mirar alrededor y toca las flechas para avanzar, igual que en la app. Esta vista usa los mismos datos que recibe el celular.</p>' +
      '<button type="button" class="sp-btn sp-btn-primary" data-close>Cerrar vista previa</button></div>');
    document.body.appendChild(phone);
    phone.addEventListener('click', function (evt) {
      if (evt.target === phone || evt.target.hasAttribute('data-close')) closePhonePreview();
      var nav = evt.target.closest && evt.target.closest('[data-dir]');
      if (nav) {
        var idx = phone._idx + (+nav.getAttribute('data-dir'));
        if (idx >= 0 && idx < S.scenes.length) showPhoneScene(S.scenes[idx].uuid);
      }
    });
    showPhoneScene(S.activeSceneUuid || S.scenes[0].uuid);
  }
  function showPhoneScene(uuid, yaw, pitch) {
    if (!phone) return;
    var sc = scene(uuid);
    if (!sc) return;
    phone._idx = S.scenes.indexOf(sc);
    $('.pt-title', phone).textContent = sc.title;
    $('.pb-label', phone).textContent = 'Parada ' + (phone._idx + 1) + ' de ' + S.scenes.length;
    $('[data-dir="-1"]', phone).disabled = phone._idx === 0;
    $('[data-dir="1"]', phone).disabled = phone._idx === S.scenes.length - 1;
    if (phone._viewer) { try { phone._viewer.destroy(); } catch (_) {} }
    phone._viewer = pannellum.viewer('phone-viewer', {
      type: 'equirectangular',
      panorama: sc.panorama_image_url || '/static/images/scene_huachon_plaza.jpg',
      autoLoad: true, showControls: false, compass: false, hfov: 90,
      yaw: yaw != null ? yaw : (sc.initial_yaw || 0), pitch: pitch != null ? pitch : (sc.initial_pitch || 0),
      northOffset: sc.heading || 0,
      hotSpots: (sc.hotspots || []).map(function (h) {
        var isNav = h.type === 'navigation' && h.target_scene_uuid;
        return {
          pitch: h.pitch, yaw: h.yaw, cssClass: 'pnlm-custom-hotspot ' + (isNav ? 'pnlm-hotspot-nav' : 'pnlm-hotspot-info'),
          createTooltipFunc: function (div) { div.innerHTML = '<span class="hs-inner-icon">' + (isNav ? '➔' : (h.type === 'photo_poi' ? '📷' : h.type === 'warning' ? '⚠️' : h.type === 'audio_guide' ? '🎧' : 'ℹ️')) + '</span>'; div.title = h.title; },
          clickHandlerFunc: function () { if (isNav) showPhoneScene(h.target_scene_uuid, h.target_yaw, h.target_pitch); else snack(h.title + (h.content ? ': ' + h.content : '')); }
        };
      })
    });
    var screen = $('.phone-viewer', phone);
    screen.classList.remove('pano-enter'); void screen.offsetWidth; screen.classList.add('pano-enter');
  }
  function closePhonePreview() {
    if (!phone) return;
    if (phone._viewer) { try { phone._viewer.destroy(); } catch (_) {} }
    phone.remove();
    phone = null;
  }

  // ------------------------------------------------------------------
  // Celebración
  // ------------------------------------------------------------------
  function celebrate(message) {
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { snack(message); return; }
    var box = el('div', 'sp-confetti');
    var colors = ['#1a73e8', '#34a853', '#fbbc04', '#ea4335', '#a142f4', '#24c1e0'];
    for (var i = 0; i < 90; i++) {
      var p = el('i');
      p.style.left = Math.random() * 100 + 'vw';
      p.style.background = colors[i % colors.length];
      p.style.animationDuration = (1.8 + Math.random() * 1.6) + 's';
      p.style.animationDelay = (Math.random() * .4) + 's';
      p.style.setProperty('--dx', (Math.random() * 200 - 100) + 'px');
      p.style.setProperty('--rot', (Math.random() * 720 - 360) + 'deg');
      box.appendChild(p);
    }
    document.body.appendChild(box);
    setTimeout(function () { box.remove(); }, 4000);
    snack(message);
  }

  // ------------------------------------------------------------------
  // Recorrido guiado (primera visita)
  // ------------------------------------------------------------------
  var COACH = [
    { sel: '.studio-stepper', title: 'Sigue los pasos', text: 'Estos 6 pasos te guían de principio a fin. Toca cualquiera para ver qué falta y hacerlo con un clic.' },
    { sel: '#map-panel', title: 'El mapa y tu mirada', text: 'El cono azul muestra hacia dónde miras en el 360°. Arrastra los marcadores para mover una parada, o suelta aquí fotos y archivos GPX.' },
    { sel: '#panorama-viewer', title: 'Añade puntos con un clic', text: 'Haz clic en cualquier lugar de la foto 360° para añadir un enlace, una foto o una advertencia. Arrastra los puntos para moverlos.' },
    { sel: '#scenes-list-container', title: 'Tus paradas', text: 'Arrastra las tarjetas para cambiar el orden. Con «Subir fotos 360°» creas muchas paradas de una vez.' },
    { sel: '#studio-global-status', title: 'Todo se guarda solo', text: 'No hay que pulsar «Guardar». Si te equivocas, usa «Deshacer» en el aviso o Ctrl+Z.' },
    { sel: '#studio-publish-btn', title: 'Publica cuando esté lista', text: 'Revisa la salud de la ruta, mira la vista celular y publícala para que aparezca en la app.' }
  ];
  var coach = null;
  function startCoachTour(force) {
    if (!force) { try { if (localStorage.getItem(TOUR_KEY)) return; } catch (_) { return; } }
    endCoachTour();
    coach = { i: 0, spot: el('div', 'coach-spot'), card: el('div', 'coach-card') };
    coach.card.setAttribute('role', 'dialog');
    document.body.appendChild(coach.spot);
    document.body.appendChild(coach.card);
    showCoachStep();
  }
  function showCoachStep() {
    var step = COACH[coach.i];
    var target = $(step.sel);
    if (!target || !target.offsetParent) { return nextCoach(); }
    var r = target.getBoundingClientRect();
    var pad = 6;
    coach.spot.style.cssText = 'left:' + (r.left - pad) + 'px;top:' + (r.top - pad) + 'px;width:' + (r.width + pad * 2) + 'px;height:' + (r.height + pad * 2) + 'px;';
    var dots = COACH.map(function (_, i) { return '<span class="' + (i === coach.i ? 'is-on' : '') + '"></span>'; }).join('');
    coach.card.innerHTML = '<div class="cc-step">Guía rápida · ' + (coach.i + 1) + ' de ' + COACH.length + '</div><h4>' + esc(step.title) + '</h4><p>' + esc(step.text) + '</p>' +
      '<div class="cc-actions"><div class="cc-dots">' + dots + '</div><div style="display:flex;gap:6px;">' +
      '<button type="button" class="sp-btn sp-btn-ghost" data-coach="skip">Saltar</button>' +
      '<button type="button" class="sp-btn sp-btn-primary" data-coach="next">' + (coach.i === COACH.length - 1 ? '¡Empezar!' : 'Siguiente') + '</button></div></div>';
    var cw = 320, ch = coach.card.offsetHeight || 180;
    var top = r.bottom + 14;
    if (top + ch > window.innerHeight - 10) top = Math.max(10, r.top - ch - 14);
    if (r.height > window.innerHeight * .5) top = Math.max(10, r.top + 20);
    var left = Math.min(Math.max(10, r.left + r.width / 2 - cw / 2), window.innerWidth - cw - 10);
    coach.card.style.top = top + 'px';
    coach.card.style.left = left + 'px';
    var nextBtn = coach.card.querySelector('[data-coach="next"]');
    if (nextBtn) nextBtn.focus();
  }
  function nextCoach() {
    if (!coach) return;
    coach.i++;
    if (coach.i >= COACH.length) endCoachTour(true);
    else showCoachStep();
  }
  function endCoachTour(completed) {
    if (!coach) return;
    coach.spot.remove();
    coach.card.remove();
    coach = null;
    try { localStorage.setItem(TOUR_KEY, '1'); } catch (_) {}
    if (completed) snack('¡Listo! Empieza por el primer paso pendiente de la barra superior.');
  }
  document.addEventListener('click', function (evt) {
    var b = evt.target.closest && evt.target.closest('[data-coach]');
    if (!b) return;
    if (b.getAttribute('data-coach') === 'next') nextCoach();
    else endCoachTour();
  });
  window.addEventListener('resize', function () { if (coach) showCoachStep(); });

  // ------------------------------------------------------------------
  // Atajos de teclado
  // ------------------------------------------------------------------
  document.addEventListener('keydown', function (evt) {
    if (evt.key === 'Escape') {
      closeContextMenu(); closePopover(); closePhonePreview(); stopNorthCalibration(); endCoachTour();
      return;
    }
    if (isTyping(evt)) return;
    if ((evt.ctrlKey || evt.metaKey) && !evt.shiftKey && evt.key.toLowerCase() === 'z') {
      evt.preventDefault();
      undoLast();
      return;
    }
    if (evt.key === 'ArrowRight' || evt.key === 'ArrowLeft') {
      if (coach || phone) return;
      var idx = S.scenes.findIndex(function (s) { return s.uuid === S.activeSceneUuid; });
      var next = S.scenes[idx + (evt.key === 'ArrowRight' ? 1 : -1)];
      if (next) { evt.preventDefault(); S.openScene(next.uuid); }
    }
  });

  // ------------------------------------------------------------------
  // Eventos del Studio
  // ------------------------------------------------------------------
  document.addEventListener('studio:scene-selected', function () {
    closeContextMenu();
    stopNorthCalibration();
    if (panoEl) { panoEl.classList.remove('pano-enter'); void panoEl.offsetWidth; panoEl.classList.add('pano-enter'); }
  });
  document.addEventListener('studio:synced', function () { loadHealth(); });
  document.addEventListener('htmx:afterSettle', function (evt) {
    var id = evt.detail && evt.detail.target && evt.detail.target.id;
    if (id === 'scenes-list-container') decorateList();
    if (id === 'scene-inspector-panel') noteState('idle');
  });

  // ------------------------------------------------------------------
  // Tooltips: nombre + qué hace, para botones que solo muestran un icono
  // ------------------------------------------------------------------
  // Controles que crean Leaflet / Pannellum (vienen sin texto o en inglés)
  var TIP_SELECTORS = [
    ['.leaflet-control-zoom-in', 'Acercar mapa', 'También con la rueda del ratón'],
    ['.leaflet-control-zoom-out', 'Alejar mapa', 'También con la rueda del ratón'],
    ['.pnlm-zoom-in', 'Acercar 360°', 'También con la rueda del ratón'],
    ['.pnlm-zoom-out', 'Alejar 360°', 'También con la rueda del ratón'],
    ['.pnlm-fullscreen-toggle-button', 'Pantalla completa', 'Ver la foto 360° a pantalla completa'],
    ['.pnlm-orientation-button', 'Usar giroscopio', 'Mover la vista con el movimiento del dispositivo'],
    ['.pnlm-compass', 'Brújula', 'Indica dónde está el norte en esta foto. Si no coincide, usa «Calibrar» en el inspector'],
    ['.stepper-progress', 'Progreso', 'Pasos completados para dejar lista la ruta'],
    ['.stepper-step', null, 'Toca para ver qué falta y hacerlo con un clic'],
    ['.phone-bottombar [data-dir="-1"]', 'Parada anterior'],
    ['.phone-bottombar [data-dir="1"]', 'Parada siguiente']
  ];
  var tipEl = el('div', 'sp-tip');
  tipEl.setAttribute('role', 'tooltip');
  tipEl.id = 'sp-tooltip';
  document.body.appendChild(tipEl);
  var tipTarget = null, tipTimer = null, tipLastHide = 0;

  function tipFor(node) {
    if (!node || node.nodeType !== 1 || node.closest('[data-hotspot-uuid], .leaflet-marker-icon')) return null;
    var host = node.closest('[data-tip], [data-tip-desc], [title], ' + TIP_SELECTORS.map(function (t) { return t[0]; }).join(', '));
    if (!host || host === document.body || host.closest('.sp-tip')) return null;
    // Un title nativo se convierte en data-tip para no mostrar dos tooltips
    if (host.hasAttribute('title')) {
      var t = host.getAttribute('title');
      host.removeAttribute('title');
      if (t) host.setAttribute('data-tip', t);
    }
    var title = host.getAttribute('data-tip');
    var desc = host.getAttribute('data-tip-desc');
    // Los textos propios en español mandan sobre los de Leaflet / Pannellum
    for (var i = 0; i < TIP_SELECTORS.length; i++) {
      if (host.matches(TIP_SELECTORS[i][0])) {
        title = TIP_SELECTORS[i][1] || title || (host.getAttribute('aria-label') || '').trim();
        desc = TIP_SELECTORS[i][2] || desc;
        break;
      }
    }
    var visible = (host.innerText || '').replace(/\s+/g, ' ').trim();
    if (!title && desc) title = visible || host.getAttribute('aria-label');
    if (!title) return null;
    // Si el botón ya muestra exactamente ese texto y no hay descripción, no hace falta tooltip
    if (!desc && visible && visible.toLowerCase().indexOf(title.toLowerCase()) >= 0) return null;
    return { host: host, title: title, desc: desc };
  }

  function showTip(info) {
    tipTarget = info.host;
    tipEl.innerHTML = '<b></b>' + (info.desc ? '<span></span>' : '');
    tipEl.firstChild.textContent = info.title;
    if (info.desc) tipEl.lastChild.textContent = info.desc;
    tipEl.className = 'sp-tip';
    var r = info.host.getBoundingClientRect();
    var tw = tipEl.offsetWidth, th = tipEl.offsetHeight;
    var below = r.bottom + 8 + th < window.innerHeight - 8;
    var top = below ? r.bottom + 8 : r.top - th - 8;
    var left = Math.min(Math.max(8, r.left + r.width / 2 - tw / 2), window.innerWidth - tw - 8);
    tipEl.style.top = Math.max(8, top) + 'px';
    tipEl.style.left = left + 'px';
    tipEl.style.setProperty('--arrow-x', Math.min(Math.max(12, r.left + r.width / 2 - left), tw - 12) + 'px');
    tipEl.classList.add(below ? 'is-below' : 'is-above', 'is-visible');
    info.host.setAttribute('aria-describedby', 'sp-tooltip');
  }
  function hideTip() {
    clearTimeout(tipTimer);
    if (tipTarget) { tipTarget.removeAttribute('aria-describedby'); tipLastHide = Date.now(); }
    tipTarget = null;
    tipEl.classList.remove('is-visible');
  }
  function scheduleTip(node, immediate) {
    var info = tipFor(node);
    if (!info) { if (tipTarget && !(node && tipTarget.contains(node))) hideTip(); return; }
    if (info.host === tipTarget) return;
    hideTip();
    // Rápido si se viene de otro tooltip (al recorrer una barra de botones)
    var delay = immediate || Date.now() - tipLastHide < 600 ? 60 : 380;
    tipTimer = setTimeout(function () { if (document.contains(info.host)) showTip(info); }, delay);
  }
  document.addEventListener('mouseover', function (evt) { scheduleTip(evt.target); });
  document.addEventListener('mouseout', function (evt) {
    if (tipTarget && !(evt.relatedTarget && tipTarget.contains(evt.relatedTarget))) hideTip();
    else if (!tipTarget) clearTimeout(tipTimer);
  });
  document.addEventListener('focusin', function (evt) {
    if (evt.target.matches && evt.target.matches(':focus-visible')) scheduleTip(evt.target, true);
  });
  document.addEventListener('focusout', hideTip);
  document.addEventListener('mousedown', hideTip, true);
  document.addEventListener('keydown', function (evt) { if (evt.key === 'Escape') hideTip(); });
  window.addEventListener('scroll', hideTip, true);
  window.addEventListener('resize', hideTip);

  // ------------------------------------------------------------------
  // API pública
  // ------------------------------------------------------------------
  window.StudioPlus = {
    onMapClick: onMapClick,
    startNorthCalibration: startNorthCalibration,
    lookAtHotspot: lookAtHotspot,
    deleteHotspot: deleteHotspot,
    togglePublish: togglePublish,
    openPhonePreview: openPhonePreview,
    startCoachTour: startCoachTour,
    pickPhotos: pickPhotos,
    autoOrder: autoOrder,
    undo: undoLast,
    refreshStepper: updateStepper
  };

  loadHealth();
  setTimeout(function () { startCoachTour(false); }, 1200);
})();
