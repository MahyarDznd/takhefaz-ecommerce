/* Auth pages: tab switch, password visibility, OTP resend timer. */
(function () {
  'use strict';

  /* Tabs: password <-> OTP login */
  var tabs = document.querySelectorAll('[data-auth-tab]');
  var panels = document.querySelectorAll('[data-auth-panel]');

  function activate(name, focus) {
    tabs.forEach(function (tab) {
      var on = tab.dataset.authTab === name;
      tab.classList.toggle('is-active', on);
      tab.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    panels.forEach(function (panel) {
      var on = panel.dataset.authPanel === name;
      panel.hidden = !on;
      if (on && focus) {
        var input = panel.querySelector('input:not([type="hidden"])');
        if (input) input.focus({ preventScroll: true });
      }
    });
  }

  tabs.forEach(function (tab) {
    tab.addEventListener('click', function () { activate(tab.dataset.authTab, true); });
  });

  /* Password show/hide */
  document.querySelectorAll('[data-password-toggle]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var input = document.getElementById(btn.dataset.target);
      if (!input) return;
      var show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      btn.setAttribute('aria-label', show ? 'پنهان کردن رمز عبور' : 'نمایش رمز عبور');
    });
  });

  /* OTP: digits only */
  var otp = document.querySelector('.otp-input');
  if (otp) {
    otp.addEventListener('input', function () {
      var digits = otp.value.replace(/[^0-9]/g, '').slice(0, 6);
      if (digits !== otp.value) otp.value = digits;
    });
  }

  /* Resend countdown */
  var resend = document.querySelector('[data-resend]');
  var timer = document.querySelector('[data-resend-timer]');
  if (resend && timer) {
    var left = parseInt(timer.textContent, 10) || 0;
    var tick = function () {
      left -= 1;
      if (left > 0) {
        timer.textContent = String(left);
        setTimeout(tick, 1000);
      } else {
        resend.disabled = false;
        resend.textContent = 'ارسال دوباره کد';
        timer = null;
      }
    };
    setTimeout(tick, 1000);
  }
})();
