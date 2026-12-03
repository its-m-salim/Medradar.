/* =========================================================
   medradar — скрипты сайта (чистый JS, без библиотек)
   Каждый блок отвечает за одну возможность и безопасно
   пропускается, если нужных элементов на странице нет.
   ========================================================= */
(function () {
  'use strict';

  var root = document.documentElement;

  // У SVG-элементов нет свойства .hidden, поэтому переключаем атрибут напрямую
  function setHidden(el, hidden) {
    if (hidden) el.setAttribute('hidden', '');
    else el.removeAttribute('hidden');
  }


  /* ---------- Тема: светлая / тёмная ---------- */
  var themeBtn = document.querySelector('[data-theme-toggle]');
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      var next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      root.dataset.theme = next;
      try { localStorage.setItem('medradar-theme', next); } catch (e) {}
    });
  }

  /* ---------- Мобильное меню ---------- */
  var header = document.getElementById('site-header');
  var burger = document.querySelector('[data-nav-toggle]');
  if (header && burger) {
    burger.addEventListener('click', function () {
      var open = header.classList.toggle('is-open');
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && header.classList.contains('is-open')) {
        header.classList.remove('is-open');
        burger.setAttribute('aria-expanded', 'false');
        burger.focus();
      }
    });
  }

  /* ---------- Всплывающие уведомления (Django messages) ---------- */
  function closeToast(toast) {
    if (toast.classList.contains('is-leaving')) return;
    toast.classList.add('is-leaving');
    setTimeout(function () { toast.remove(); }, 300);
  }
  document.querySelectorAll('.toast').forEach(function (toast) {
    var bar = toast.querySelector('.toast__bar');
    // когда полоска времени закончилась — убираем уведомление
    if (bar) bar.addEventListener('animationend', function () { closeToast(toast); });
    var btn = toast.querySelector('[data-toast-close]');
    if (btn) btn.addEventListener('click', function () { closeToast(toast); });
  });

  // Показать своё уведомление из JS (используется в заглушке поиска)
  function showToast(text, kind) {
    var box = document.querySelector('.toasts');
    if (!box) {
      box = document.createElement('div');
      box.className = 'toasts';
      box.setAttribute('aria-live', 'polite');
      document.body.appendChild(box);
    }
    var toast = document.createElement('div');
    toast.className = 'toast toast--' + (kind || 'info');
    toast.setAttribute('role', 'status');
    toast.innerHTML =
      '<svg class="ic" aria-hidden="true"><use href="#i-info"/></svg>' +
      '<div class="toast__text"></div>' +
      '<button type="button" class="toast__close" aria-label="Закрыть уведомление"><svg class="ic" aria-hidden="true"><use href="#i-x"/></svg></button>' +
      '<span class="toast__bar"></span>';
    toast.querySelector('.toast__text').textContent = text; // textContent — безопасно
    toast.querySelector('.toast__close').addEventListener('click', function () { closeToast(toast); });
    toast.querySelector('.toast__bar').addEventListener('animationend', function () { closeToast(toast); });
    box.appendChild(toast);
  }

  /* ---------- Показать / скрыть пароль ---------- */
  document.querySelectorAll('[data-toggle-password]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var input = btn.parentElement.querySelector('input');
      if (!input) return;
      var show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      btn.classList.toggle('is-on', show);
      btn.setAttribute('aria-label', show ? 'Скрыть пароль' : 'Показать пароль');
    });
  });

  /* ---------- Надёжность пароля ---------- */
  var meter = document.querySelector('[data-meter-for]');
  if (meter) {
    var pwInput = document.getElementById(meter.dataset.meterFor);
    var meterText = document.querySelector('[data-meter-text]');
    var labels = ['', 'Слишком простой', 'Можно лучше', 'Хороший пароль', 'Надёжный пароль'];

    var score = function (pw) {
      if (!pw) return 0;
      var s = 0;
      if (pw.length >= 8) s++;
      if (/[a-zа-яё]/.test(pw) && /[A-ZА-ЯЁ]/.test(pw)) s++;
      if (/\d/.test(pw)) s++;
      if (/[^\wа-яёА-ЯЁ]/.test(pw) || pw.length >= 12) s++;
      return Math.max(1, s);
    };

    if (pwInput) {
      pwInput.addEventListener('input', function () {
        var lvl = score(pwInput.value);
        meter.dataset.level = lvl;
        if (meterText) meterText.textContent = labels[lvl];
      });
    }
  }

  /* ---------- Совпадение паролей при регистрации ---------- */
  var note = document.querySelector('[data-match-note]');
  if (note) {
    var p1 = document.getElementById(note.dataset.pw1);
    var p2 = document.getElementById(note.dataset.pw2);
    var check = function () {
      if (!p2.value) { note.textContent = ''; note.className = 'live-note'; return; }
      var same = p1.value === p2.value;
      note.textContent = same ? 'Пароли совпадают' : 'Пароли пока не совпадают';
      note.className = 'live-note ' + (same ? 'is-ok' : 'is-bad');
    };
    if (p1 && p2) {
      p1.addEventListener('input', check);
      p2.addEventListener('input', check);
    }
  }

  /* ---------- Ввод кода из письма: 6 ячеек -> одно поле code ---------- */
  var otpForm = document.querySelector('[data-otp]');
  if (otpForm) {
    var cells = Array.prototype.slice.call(otpForm.querySelectorAll('.otp__cell'));
    var hidden = otpForm.querySelector('[data-otp-value]');

    var sync = function () {
      hidden.value = cells.map(function (c) { return c.value; }).join('');
      cells.forEach(function (c) { c.classList.toggle('is-filled', c.value !== ''); });
    };

    if (cells.length) cells[0].focus(); // курсор сразу в первой ячейке

    cells.forEach(function (cell, i) {
      cell.addEventListener('input', function () {
        cell.value = cell.value.replace(/\D/g, '').slice(0, 1); // только цифры
        sync();
        if (cell.value && i < cells.length - 1) cells[i + 1].focus();
      });
      cell.addEventListener('keydown', function (e) {
        if (e.key === 'Backspace' && !cell.value && i > 0) {
          cells[i - 1].focus();
          cells[i - 1].value = '';
          sync();
        } else if (e.key === 'ArrowLeft' && i > 0) {
          cells[i - 1].focus();
        } else if (e.key === 'ArrowRight' && i < cells.length - 1) {
          cells[i + 1].focus();
        }
      });
      cell.addEventListener('focus', function () { cell.select(); });
      // вставка всего кода сразу (Ctrl+V или подсказка клавиатуры телефона)
      cell.addEventListener('paste', function (e) {
        var text = (e.clipboardData || window.clipboardData).getData('text').replace(/\D/g, '');
        if (!text) return;
        e.preventDefault();
        cells.forEach(function (c, k) { c.value = text[k] || ''; });
        sync();
        cells[Math.min(text.length, cells.length - 1)].focus();
      });
    });
  }

  /* ---------- Кнопка «в процессе» при отправке формы ---------- */
  document.querySelectorAll('form[data-loading]').forEach(function (form) {
    form.addEventListener('submit', function () {
      var btn = form.querySelector('button[type="submit"].btn--primary');
      if (!btn) return;
      // откладываем, чтобы форма успела отправиться
      setTimeout(function () { btn.classList.add('is-loading'); }, 0);
    });
  });
  // если вернулись назад кнопкой браузера — снимаем «загрузку»
  window.addEventListener('pageshow', function (e) {
    if (e.persisted) document.querySelectorAll('.is-loading').forEach(function (b) { b.classList.remove('is-loading'); });
  });

  /* ---------- Заглушка поиска ---------- */
  var searchForm = document.querySelector('[data-stub-search]');
  if (searchForm) {
    searchForm.addEventListener('submit', function (e) {
      e.preventDefault();
      showToast('Поиск ещё в разработке. Скоро здесь появятся аптеки и цены.', 'info');
    });
  }
  document.querySelectorAll('[data-fill]').forEach(function (chip) {
    chip.addEventListener('click', function () {
      var searchInput = document.getElementById('medicine-search');
      if (!searchInput) return;
      searchInput.value = chip.dataset.fill;
      searchInput.focus();
    });
  });

  /* ---------- Появление блока при прокрутке (один раз) ---------- */
  var reveal = document.querySelectorAll('[data-reveal]');
  if (reveal.length) {
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); }
        });
      }, { threshold: 0.35 });
      reveal.forEach(function (el) { io.observe(el); });
    } else {
      reveal.forEach(function (el) { el.classList.add('is-in'); });
    }
  }

  /* ---------- Создание аптеки: живой предпросмотр карточки ---------- */
  var pform = document.querySelector('[data-pharmacy-form]');
  var card = document.querySelector('[data-preview]');
  if (pform && card) {
    var setText = function (el, text) {
      var empty = !text;
      if (el.dataset.pv === 'about') {
        el.textContent = text;
        el.classList.toggle('is-empty', empty); // пустое описание скрываем
        return;
      }
      el.textContent = empty ? el.dataset.empty : text;
      el.classList.toggle('is-empty', empty);
    };

    var letterEl = card.querySelector('[data-pv-letter]');
    var defaultIcon = card.querySelector('[data-pv-default]');
    var logoImg = card.querySelector('[data-pv-img]');

    var updateLogoBox = function () {
      var nameInput = document.getElementById('id_name');
      var name = nameInput ? nameInput.value.trim() : '';
      var hasImg = !logoImg.hasAttribute('hidden');
      letterEl.textContent = name ? name.charAt(0).toUpperCase() : '';
      setHidden(letterEl, hasImg || !name);
      setHidden(defaultIcon, hasImg || !!name);
    };

    card.querySelectorAll('[data-pv]').forEach(function (el) {
      var input = document.getElementById('id_' + el.dataset.pv);
      if (!input) return;
      var render = function () {
        var value = input.value.trim();
        if (input.tagName === 'SELECT') {
          value = input.value ? input.options[input.selectedIndex].text : '';
        }
        setText(el, value);
        if (el.dataset.pv === 'name') updateLogoBox();
      };
      input.addEventListener('input', render);
      input.addEventListener('change', render);
      render(); // сразу показываем уже введённые данные (например, после ошибки формы)
    });

    // Логотип: превью в предпросмотре и в зоне загрузки
    var fileInput = document.getElementById('id_logo');
    var drop = document.querySelector('[data-drop]');
    if (fileInput && drop) {
      var dropImg = drop.querySelector('[data-drop-img]');
      var dropDefault = drop.querySelector('[data-drop-default]');
      var dropTitle = drop.querySelector('[data-drop-title]');
      var dropSub = drop.querySelector('[data-drop-sub]');
      var currentUrl = null;

      fileInput.addEventListener('change', function () {
        var file = fileInput.files && fileInput.files[0];
        if (currentUrl) { URL.revokeObjectURL(currentUrl); currentUrl = null; }

        if (file && file.type.indexOf('image/') === 0) {
          currentUrl = URL.createObjectURL(file);
          dropImg.src = currentUrl; setHidden(dropImg, false); setHidden(dropDefault, true);
          logoImg.src = currentUrl; setHidden(logoImg, false);
          dropTitle.textContent = file.name;
          dropSub.textContent = 'Нажмите, чтобы выбрать другой файл.';
        } else {
          setHidden(dropImg, true); setHidden(dropDefault, false); setHidden(logoImg, true);
          dropTitle.textContent = 'Загрузите логотип';
          dropSub.textContent = file ? 'Выберите файл-изображение: PNG или JPG.' : 'Перетащите файл сюда или нажмите. Лучше квадратный PNG или JPG.';
          if (file) fileInput.value = '';
        }
        updateLogoBox();
      });

      ['dragenter', 'dragover'].forEach(function (ev) {
        drop.addEventListener(ev, function () { drop.classList.add('is-over'); });
      });
      ['dragleave', 'drop'].forEach(function (ev) {
        drop.addEventListener(ev, function () { drop.classList.remove('is-over'); });
      });
    }
    updateLogoBox();
  }
})();
