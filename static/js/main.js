/* =====================================================================
   VoltSlot front-end interactions
   - flash alerts (dismiss + auto fade)
   - confirm dialogs for destructive forms
   - password reveal + demo credential fill
   - hero count-up stats
   - booking modal: plug matching + live cost estimate
   - admin/vehicle form modal prefilling
   - double-submit guard
   ===================================================================== */
(function () {
  'use strict';

  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));

  /* ---------------- flash alerts ---------------- */
  $$('[data-flash]').forEach((el) => {
    const close = () => {
      el.classList.add('is-leaving');
      setTimeout(() => el.remove(), 320);
    };
    const btn = $('[data-flash-close]', el);
    if (btn) btn.addEventListener('click', close);
    setTimeout(close, 9000);
  });

  /* ---------------- destructive form confirms ---------------- */
  $$('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (e) => {
      if (!window.confirm(form.dataset.confirm)) e.preventDefault();
    });
  });

  /* ---------------- password reveal ---------------- */
  $$('[data-toggle-password]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const input = btn.parentElement.querySelector('input');
      const shown = input.type === 'text';
      input.type = shown ? 'password' : 'text';
      btn.innerHTML = shown ? '<i class="bi bi-eye"></i>' : '<i class="bi bi-eye-slash"></i>';
      btn.setAttribute('aria-label', shown ? 'Show password' : 'Hide password');
    });
  });

  /* ---------------- demo credential chips ---------------- */
  $$('[data-fill-email]').forEach((chip) => {
    chip.addEventListener('click', () => {
      const form = chip.closest('form') || $('form[data-demo-form]');
      const email = $('#email', form);
      const pass = $('#password', form);
      if (email) { email.value = chip.dataset.fillEmail; email.dispatchEvent(new Event('input')); }
      if (pass) { pass.value = chip.dataset.fillPassword; pass.dispatchEvent(new Event('input')); }
      if (email) email.focus();
    });
  });

  /* ---------------- hero count-up ---------------- */
  $$('[data-count]').forEach((el) => {
    const target = parseFloat(el.dataset.count) || 0;
    const decimals = String(el.dataset.count).includes('.') ? 2 : 0;
    const dur = 1400;
    let start = null;
    const step = (ts) => {
      if (start === null) start = ts;
      const p = Math.min((ts - start) / dur, 1);
      const eased = 1 - Math.pow(1 - p, 3);
      const val = target * eased;
      el.textContent = decimals
        ? val.toFixed(decimals)
        : Math.round(val).toLocaleString('en-IN');
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });

  /* ---------------- double-submit guard ---------------- */
  $$('form').forEach((form) => {
    form.addEventListener('submit', () => {
      const btn = form.querySelector('button[type="submit"]:not([data-allow-double])');
      if (!btn) return;
      setTimeout(() => {
        btn.disabled = true;
        btn.dataset.label = btn.innerHTML;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-1" role="status"></span>Working…';
      }, 0);
      setTimeout(() => {           // safety re-enable (validation bounce-back)
        btn.disabled = false;
        if (btn.dataset.label) btn.innerHTML = btn.dataset.label;
      }, 4000);
    });
  });

  /* ---------------- booking modal ---------------- */
  const bookModalEl = $('#bookModal');
  if (bookModalEl) {
    const modal = new bootstrap.Modal(bookModalEl);
    const dateInput = $('#date');
    const startInput = $('#start_time');
    const endInput = $('#end_time');
    const vehicleSelect = $('#vehicle_id');
    const plugHint = $('#plugHint');
    const LOAD_FACTOR = 0.9;

    const pad = (n) => String(n).padStart(2, '0');
    const todayStr = (() => {
      const d = new Date();
      return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    })();
    dateInput.min = todayStr;
    if (!dateInput.value || dateInput.value < todayStr) dateInput.value = todayStr;

    // default window: next whole hour, one hour long
    if (!startInput.dataset.touched) {
      const now = new Date();
      const h = (now.getHours() + 1) % 24;
      startInput.value = `${pad(h)}:00`;
      endInput.value = `${pad((h + 1) % 24)}:00`;
    }

    let power = 0, rate = 0;

    function recompute() {
      const sh = startInput.value, eh = endInput.value;
      if (!sh || !eh || !power || !rate) return;
      const [sm, s] = sh.split(':').map(Number);
      const [em, e] = eh.split(':').map(Number);
      let mins = (em * 60 + e) - (sm * 60 + s);
      if (mins <= 0) { $('#est-energy').textContent = '— kWh'; $('#est-total').textContent = '₹—'; return; }
      const hours = mins / 60;
      const energy = power * hours * LOAD_FACTOR;
      const total = energy * rate;
      $('#est-energy').textContent = `${energy.toFixed(2)} kWh`;
      $('#est-total').textContent = `₹${total.toFixed(2)}`;
    }

    function applyPlugFilter(plug) {
      if (!vehicleSelect) return;
      let firstMatch = null;
      $$('option', vehicleSelect).forEach((opt) => {
        if (!opt.value) return;
        const match = opt.dataset.plug === plug;
        opt.disabled = !match;
        if (match && !firstMatch) firstMatch = opt;
      });
      const selected = vehicleSelect.selectedOptions[0];
      if (!selected || selected.disabled) vehicleSelect.value = firstMatch ? firstMatch.value : '';
      if (plugHint) {
        plugHint.textContent = firstMatch
          ? `Only ${plug} vehicles can use this charger — matched automatically.`
          : `You have no ${plug} vehicle yet — add one to book this charger.`;
        plugHint.style.color = firstMatch ? '' : 'var(--red)';
      }
    }

    $$('[data-book]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const d = btn.dataset;
        power = parseFloat(d.power) || 0;
        rate = parseFloat(d.rate) || 0;
        $('#bm-charger').textContent = '#' + d.charger;
        $('#bm-charger-input').value = d.charger;
        $('#bm-station').textContent = d.station;
        $('#bm-power').textContent = d.power;
        $('#bm-rate').textContent = d.rate;
        $('#bm-id').textContent = 'CHARGER #' + d.charger;
        const plugEl = $('#bm-plug');
        plugEl.textContent = d.plug;
        plugEl.className = 'plug-chip plug-chip--' + d.plug.toLowerCase().replace(/-/g, '');
        applyPlugFilter(d.plug);
        recompute();
        modal.show();
      });
    });

    [dateInput, startInput, endInput].forEach((inp) => {
      inp.addEventListener('change', recompute);
      inp.addEventListener('input', recompute);
    });
    if (vehicleSelect) vehicleSelect.addEventListener('change', recompute);
  }

  /* ---------------- vehicle modal (add / edit) ---------------- */
  const vehicleModalEl = $('#vehicleModal');
  if (vehicleModalEl) {
    const form = $('#vehicleForm');
    const title = $('#vehicleModalLabel');
    const submit = $('#vehicleSubmit');
    const reg = $('#v_reg');

    const reset = () => {
      form.action = '/vehicles/add';
      title.textContent = 'Add vehicle';
      submit.textContent = 'Save vehicle';
      form.reset();
      reg.readOnly = false;
      reg.required = true;
    };

    $$('[data-vehicle-reset]').forEach((b) => b.addEventListener('click', reset));
    vehicleModalEl.addEventListener('show.bs.modal', (e) => {
      const src = e.relatedTarget;
      if (!src || !src.hasAttribute('data-vehicle-edit')) { reset(); return; }
      const d = src.dataset;
      form.action = `/vehicles/${d.id}/edit`;
      title.textContent = `Edit ${d.reg}`;
      submit.textContent = 'Update vehicle';
      reg.value = d.reg;
      reg.readOnly = true;
      $('#v_model').value = d.model;
      $('#v_kwh').value = d.kwh;
      $('#v_plug').value = d.plug;
    });
  }

  /* ---------------- station modal ---------------- */
  const stationModalEl = $('#stationModal');
  if (stationModalEl) {
    const form = $('#stationForm');
    const title = $('#stationModalLabel');
    const idInput = $('#s_id');
    const actionInput = $('#s_action');

    const reset = () => {
      form.reset();
      title.textContent = 'Add station';
      actionInput.value = 'add';
      idInput.value = '';
    };

    $$('[data-station-reset]').forEach((b) => b.addEventListener('click', reset));
    stationModalEl.addEventListener('show.bs.modal', (e) => {
      const src = e.relatedTarget;
      if (!src || !src.hasAttribute('data-station-edit')) { reset(); return; }
      const d = src.dataset;
      title.textContent = `Edit #${d.id} · ${d.name}`;
      actionInput.value = 'edit';
      idInput.value = d.id;
      $('#s_name').value = d.name;
      $('#s_city').value = d.city;
      $('#s_address').value = d.address;
      $('#s_status').value = d.status;
    });
  }

  /* ---------------- charger modal ---------------- */
  const chargerModalEl = $('#chargerModal');
  if (chargerModalEl) {
    const form = $('#chargerForm');
    const title = $('#chargerModalLabel');
    const idInput = $('#c_id');
    const actionInput = $('#c_action');

    const reset = () => {
      form.reset();
      title.textContent = 'Add charger';
      actionInput.value = 'add';
      idInput.value = '';
    };

    $$('[data-charger-reset]').forEach((b) => b.addEventListener('click', reset));
    chargerModalEl.addEventListener('show.bs.modal', (e) => {
      const src = e.relatedTarget;
      if (!src || !src.hasAttribute('data-charger-edit')) { reset(); return; }
      const d = src.dataset;
      title.textContent = `Edit charger #${d.id}`;
      actionInput.value = 'edit';
      idInput.value = d.id;
      $('#c_station').value = d.station;
      $('#c_plug').value = d.plug;
      $('#c_power').value = d.power;
      $('#c_rate').value = d.rate;
      $('#c_status').value = d.status;
    });
  }

  /* ---------------- nav shadow on scroll ---------------- */
  const nav = $('.app-nav');
  if (nav) {
    const onScroll = () => {
      nav.style.boxShadow = window.scrollY > 8
        ? '0 10px 30px -20px rgba(11,31,23,.35)' : 'none';
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }
})();
