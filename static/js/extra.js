/* =========================================================
   medradar — дополнительные скрипты (чистый JS)
   1. Подтверждение опасных действий    2. Автоотправка фильтров
   3. Превью выбранного файла           4. Геолокация в форме аптеки
   5. Настоящий радар: метки по координатам аптек
   Координаты покупателя остаются в браузере: никуда не отправляются и не сохраняются.
   ========================================================= */
(function () {
  'use strict';

  /* ---------- 1. <form data-confirm="Текст вопроса"> ---------- */
  document.querySelectorAll('form[data-confirm]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      if (!window.confirm(form.dataset.confirm)) e.preventDefault();
    });
  });

  /* ---------- 2. [data-autosubmit]: форма отправляется при смене фильтра ---------- */
  document.querySelectorAll('[data-autosubmit]').forEach(function (box) {
    box.addEventListener('change', function () {
      var form = box.closest('form');
      if (form) form.submit();
    });
  });

  /* ---------- 3. Превью файла (фото лекарства) ---------- */
  document.querySelectorAll('[data-file-preview]').forEach(function (box) {
    var input = box.querySelector('input[type="file"]');
    var img = box.querySelector('[data-fp-img]');
    var icon = box.querySelector('[data-fp-icon]');
    var title = box.querySelector('[data-fp-title]');
    var sub = box.querySelector('[data-fp-sub]');
    var url = null;
    if (!input) return;

    input.addEventListener('change', function () {
      var file = input.files && input.files[0];
      if (url) { URL.revokeObjectURL(url); url = null; }
      if (file && file.type.indexOf('image/') === 0) {
        url = URL.createObjectURL(file);
        img.src = url; img.removeAttribute('hidden'); icon.setAttribute('hidden', '');
        title.textContent = file.name;
        sub.textContent = 'Нажмите, чтобы выбрать другой файл.';
      } else {
        if (file) input.value = '';
        sub.textContent = file ? 'Нужен файл-изображение: PNG или JPG.' : sub.dataset.default;
      }
    });
    ['dragenter', 'dragover'].forEach(function (ev) {
      box.addEventListener(ev, function () { box.classList.add('is-over'); });
    });
    ['dragleave', 'drop'].forEach(function (ev) {
      box.addEventListener(ev, function () { box.classList.remove('is-over'); });
    });
  });

  /* ---------- Общее: определение местоположения ---------- */
  function locate(onOk, onFail) {
    if (!('geolocation' in navigator)) {
      return onFail('Браузер не поддерживает геолокацию.');
    }
    if (window.isSecureContext === false) {
      return onFail('Геолокация работает только на localhost или по HTTPS.');
    }
    navigator.geolocation.getCurrentPosition(function (pos) {
      onOk({ lat: pos.coords.latitude, lon: pos.coords.longitude, acc: pos.coords.accuracy });
    }, function (err) {
      var text = {
        1: 'Доступ к местоположению запрещён.',
        2: 'Не удалось определить местоположение.',
        3: 'Определение заняло слишком много времени.'
      };
      onFail(text[err.code] || text[2]);
    }, { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 });
  }

  /* ---------- 4. Форма аптеки: кнопка «Определить местоположение» ---------- */
  document.querySelectorAll('[data-geo-fill]').forEach(function (btn) {
    var form = btn.closest('form');
    var lat = form.querySelector('#id_latitude');
    var lon = form.querySelector('#id_longitude');
    var status = form.querySelector('[data-geo-status]');
    if (!lat || !lon) return;

    btn.addEventListener('click', function () {
      btn.disabled = true;
      status.textContent = 'Определяем местоположение…';
      locate(function (p) {
        lat.value = p.lat.toFixed(6);
        lon.value = p.lon.toFixed(6);
        status.textContent = 'Готово, точность около ' + Math.round(p.acc) + ' м. Проверьте цифры, при необходимости поправьте вручную.';
        btn.disabled = false;
      }, function (msg) {
        status.textContent = msg + ' Аптеку можно сохранить и без координат.';
        btn.disabled = false;
      });
    });
  });

  /* ---------- 5. Радар ---------- */
  var STEPS = [0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 5000, 20000]; // км

  function toRad(d) { return d * Math.PI / 180; }

  // расстояние по поверхности Земли (формула гаверсинусов), км
  function distanceKm(a, b) {
    var dLat = toRad(b.lat - a.lat), dLon = toRad(b.lon - a.lon);
    var h = Math.pow(Math.sin(dLat / 2), 2) +
      Math.cos(toRad(a.lat)) * Math.cos(toRad(b.lat)) * Math.pow(Math.sin(dLon / 2), 2);
    return 2 * 6371 * Math.asin(Math.min(1, Math.sqrt(h)));
  }

  // направление от a к b в градусах: 0 — север, 90 — восток (как идёт луч радара)
  function bearingDeg(a, b) {
    var f1 = toRad(a.lat), f2 = toRad(b.lat), dl = toRad(b.lon - a.lon);
    var y = Math.sin(dl) * Math.cos(f2);
    var x = Math.cos(f1) * Math.sin(f2) - Math.sin(f1) * Math.cos(f2) * Math.cos(dl);
    return (Math.atan2(y, x) * 180 / Math.PI + 360) % 360;
  }

  function formatDistance(km) {
    if (km < 1) return (Math.round(km * 100) * 10) + ' м';
    return km.toLocaleString('ru-RU', { maximumFractionDigits: km < 10 ? 1 : 0 }) + ' км';
  }

  function formatRange(km) {
    return km < 1 ? Math.round(km * 1000) + ' м' : km + ' км';
  }

  // масштаб подбираем по 5 ближайшим аптекам, чтобы метки не слипались в центре
  function pickRange(sorted) {
    if (!sorted.length) return STEPS[0];
    var ref = sorted[Math.min(4, sorted.length - 1)];
    for (var i = 0; i < STEPS.length; i++) {
      if (ref <= STEPS[i] * 0.92) return STEPS[i];
    }
    return STEPS[STEPS.length - 1];
  }

  function hasCoords(it) { return isFinite(it.lat) && isFinite(it.lon); }

  // Аптеки берём из карточек на странице ([data-radar-item]) или из JSON #radar-data
  function readItems(scope) {
    var list = [];
    scope.querySelectorAll('[data-radar-item]').forEach(function (el, i) {
      list.push({
        el: el, order: i, d: null,
        name: el.dataset.name || '',
        lat: parseFloat(el.dataset.lat), lon: parseFloat(el.dataset.lon),
        stale: el.hasAttribute('data-stale')
      });
    });
    var json = document.getElementById('radar-data');
    if (!list.length && json) {
      try {
        JSON.parse(json.textContent).forEach(function (p, i) {
          list.push({
            el: null, order: i, d: null, name: p.name,
            lat: p.lat == null ? NaN : Number(p.lat),
            lon: p.lon == null ? NaN : Number(p.lon),
            stale: !!p.stale
          });
        });
      } catch (e) { /* битый JSON — радар просто останется пустым */ }
    }
    return list;
  }

  // Узнаём, где сейчас луч, чтобы метка вспыхнула ровно в момент его прохождения
  function sweepInfo(radar) {
    var T = parseFloat(getComputedStyle(radar).getPropertyValue('--t')) || 7;
    var elapsed = 0;
    var sweep = radar.querySelector('.radar__sweep');
    if (sweep && sweep.getAnimations) {
      var a = sweep.getAnimations()[0];
      if (a && typeof a.currentTime === 'number') elapsed = a.currentTime / 1000;
    }
    return { T: T, elapsed: elapsed };
  }

  function flash(el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    el.classList.add('is-flash');
    setTimeout(function () { el.classList.remove('is-flash'); }, 1800);
  }

  function initRadar(radar) {
    var scope = radar.closest('[data-radar-scope]') || document;
    var btn = scope.querySelector('[data-radar-locate]');
    var statusEl = scope.querySelector('[data-radar-status]');
    var nearestEl = scope.querySelector('[data-radar-nearest]');
    var sortBox = scope.querySelector('[data-radar-sort]');
    var listBox = scope.querySelector('[data-radar-list]');
    var items = readItems(scope);
    var mode = 'distance';

    function say(text) { if (statusEl) statusEl.textContent = text; }

    // порядок карточек: по расстоянию или как пришло с сервера (по цене)
    function reorder() {
      if (!listBox) return;
      items.filter(function (i) { return i.el; }).sort(function (a, b) {
        if (mode === 'distance') {
          var da = a.d == null ? Infinity : a.d;
          var db = b.d == null ? Infinity : b.d;
          if (da !== db) return da - db;
        }
        return a.order - b.order;
      }).forEach(function (i) { listBox.appendChild(i.el); });
    }

    function draw(me) {
      var withCoords = items.filter(hasCoords);
      items.forEach(function (it) {
        it.d = hasCoords(it) ? distanceKm(me, it) : null;
        it.brg = hasCoords(it) ? bearingDeg(me, it) : 0;
      });
      withCoords.sort(function (a, b) { return a.d - b.d; });

      var range = pickRange(withCoords.map(function (i) { return i.d; }));
      var sw = sweepInfo(radar);
      var core = radar.querySelector('.radar__core');
      radar.querySelectorAll('.blip[data-live]').forEach(function (b) { b.remove(); });

      var shown = 0;
      withCoords.forEach(function (it) {
        if (it.d > range * 0.95) return; // за пределами радара — остаётся только в списке
        shown++;
        var rad = toRad(it.brg), f = it.d / range;
        var p = it.brg / 360; // доля оборота луча, когда он пройдёт над меткой
        var b = document.createElement('span');
        b.className = 'blip blip--live' + (it.stale ? ' blip--stale' : '');
        b.setAttribute('data-live', '1');
        b.style.setProperty('--x', (50 + 50 * f * Math.sin(rad)).toFixed(2) + '%');
        b.style.setProperty('--y', (50 - 50 * f * Math.cos(rad)).toFixed(2) + '%');
        b.style.setProperty('--p', p.toFixed(4));
        b.style.animationDelay = ((((p * sw.T - sw.elapsed) % sw.T) + sw.T) % sw.T) + 's';
        b.title = it.name + ' — ' + formatDistance(it.d);
        if (it.el) b.addEventListener('click', function () { flash(it.el); });
        radar.insertBefore(b, core);
      });

      // расстояние в карточках
      items.forEach(function (it) {
        var tag = it.el && it.el.querySelector('[data-distance]');
        if (!tag) return;
        if (it.d == null) { tag.setAttribute('hidden', ''); return; }
        tag.textContent = '≈ ' + formatDistance(it.d);
        tag.removeAttribute('hidden');
      });

      if (sortBox) sortBox.removeAttribute('hidden');
      reorder();

      if (nearestEl) {
        nearestEl.textContent = withCoords.length
          ? 'Ближайшая: ' + withCoords[0].name + ' — ' + formatDistance(withCoords[0].d)
          : '';
      }
      say('На радаре ' + shown + ' из ' + withCoords.length + '. Радиус ' + formatRange(range) +
        ', каждое кольцо — ' + formatRange(range / 4) + '. Север сверху.');
    }

    if (btn) {
      btn.addEventListener('click', function () {
        if (!items.some(hasCoords)) {
          say('У аптек пока нет координат, расстояние показать нельзя.');
          return;
        }
        btn.disabled = true;
        say('Определяем местоположение…');
        locate(function (me) {
          btn.disabled = false;
          draw(me);
        }, function (msg) {
          btn.disabled = false;
          say(msg + ' Выберите город в поиске.');
        });
      });
    }

    if (sortBox) {
      sortBox.querySelectorAll('button[data-sort]').forEach(function (b) {
        b.addEventListener('click', function () {
          mode = b.dataset.sort;
          sortBox.querySelectorAll('button[data-sort]').forEach(function (x) {
            x.setAttribute('aria-pressed', x === b ? 'true' : 'false');
          });
          reorder();
        });
      });
    }
  }

  document.querySelectorAll('[data-radar]').forEach(initRadar);
})();
