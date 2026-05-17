/**
 * 后台编排脚本（经典脚本，无 ES Module）
 *
 * 依赖：先加载 Chart.js UMD，再按顺序加载 charts/*.js 与 chart-kit.js，
 * 最后执行本文件。通过 window.FeedbackPortalCharts 与图表子模块解耦。
 */
(function () {
  'use strict';

  var dashRoot = document.getElementById('dashRoot');
  var dashAlert = document.getElementById('dashAlert');
  var btnLoad = document.getElementById('btnLoad');
  var tokenInput = document.getElementById('adminToken');
  var chartLibError = document.getElementById('chartLibError');
  var chartJsPromise = null;
  var CHART_JS_URL = 'https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js';

  function showDashAlert(kind, msg) {
    dashAlert.className = 'alert alert-' + kind;
    dashAlert.textContent = msg;
    dashAlert.classList.remove('d-none');
  }

  function loadChartJs() {
    if (typeof window.Chart !== 'undefined') {
      return Promise.resolve(window.Chart);
    }
    if (chartJsPromise) {
      return chartJsPromise;
    }

    chartJsPromise = new Promise(function (resolve, reject) {
      var script = document.createElement('script');
      script.src = CHART_JS_URL;
      script.async = true;
      script.onload = function () { resolve(window.Chart); };
      script.onerror = function () {
        chartJsPromise = null;
        reject(new Error('Chart.js 未能从 CDN 加载'));
      };
      document.head.appendChild(script);
    });

    return chartJsPromise;
  }

  function getChart(maxMs) {
    var deadline = Date.now() + maxMs;
    var loadError = null;
    return new Promise(function (resolve, reject) {
      function tick() {
        if (typeof window.Chart !== 'undefined') {
          resolve(window.Chart);
          return;
        }
        if (loadError) {
          reject(loadError);
          return;
        }
        if (Date.now() > deadline) {
          reject(new Error('Chart.js 未及时就绪（请确认 CDN 可访问）'));
          return;
        }
        setTimeout(tick, 30);
      }
      loadChartJs().catch(function (e) {
        loadError = e;
      });
      tick();
    });
  }

  /**
   * fetch() 要求请求头值为 ISO-8859-1（Latin-1）；含中文/全角/表情等 Unicode 会抛错：
   * "String contains non ISO-8859-1 code point"
   * 因此令牌在浏览器侧仅允许可打印 ASCII（与常见随机密钥习惯一致）。
   */
  function assertAsciiBearerToken(raw) {
    if (!/^[\x20-\x7E]+$/.test(raw)) {
      throw new Error(
        '令牌只能包含英文、数字与常见英文标点（ASCII）。' +
        '请勿使用中文、全角符号或表情；请把服务器 .env / compose 里的 ADMIN_TOKEN 改成纯 ASCII 后再试。'
      );
    }
  }

  btnLoad.addEventListener('click', function () {
    dashAlert.classList.add('d-none');
    var token = tokenInput.value.trim();
    if (!token) {
      showDashAlert('warning', '请先输入 Admin Token。');
      return;
    }
    try {
      assertAsciiBearerToken(token);
    } catch (err) {
      showDashAlert('danger', err.message || String(err));
      return;
    }

    var F = window.FeedbackPortalCharts;
    if (!F || typeof F.renderDashboard !== 'function') {
      showDashAlert(
        'danger',
        '图表脚本未就绪：请强制刷新页面(Ctrl+F5)或检查静态文件是否被缓存/拦截。'
      );
      return;
    }

    btnLoad.disabled = true;
    btnLoad.textContent = '加载中…';
    F.destroyAllCharts();

    getChart(8000)
      .then(function (ChartRef) {
        return fetch('/api/admin/stats', {
          method: 'GET',
          headers: { Authorization: 'Bearer ' + token }
        }).then(function (res) {
          return res.json().then(function (body) {
            return { res: res, body: body, ChartRef: ChartRef };
          });
        });
      })
      .then(function (pack) {
        if (!pack.res.ok || !pack.body.ok) {
          throw new Error(pack.body.error || ('HTTP ' + pack.res.status));
        }
        F.renderDashboard(dashRoot, pack.body.data, pack.ChartRef);
      })
      .catch(function (e) {
        if (chartLibError && /Chart\.js/.test(e.message || String(e))) {
          chartLibError.textContent =
            'Chart.js 未能从 CDN 加载（常见于无外网或代理拦截）。' +
            '请换网络或将 Chart.js 改为内网可访问的地址后再部署。';
          chartLibError.classList.remove('d-none');
        }
        showDashAlert('danger', '加载失败：' + (e.message || String(e)));
      })
      .finally(function () {
        btnLoad.disabled = false;
        btnLoad.textContent = '加载统计数据';
      });
  });
})();
