/**
 * 图表套件调度入口（经典脚本，无 ES import）
 *
 * 解耦说明：各题型仍分文件实现并挂到 FeedbackPortalCharts；
 * 本文件只负责 destroy 生命周期与 renderDashboard 编排，主页面脚本不直接 new Chart。
 */
(function (W) {
  'use strict';
  var F = (W.FeedbackPortalCharts = W.FeedbackPortalCharts || {});
  var _instances = [];

  F.destroyAllCharts = function () {
    _instances.forEach(function (c) {
      try {
        c.destroy();
      } catch (_e) {
        /* ignore */
      }
    });
    _instances.length = 0;
  };

  function safeBlock(block, fallbackTitle) {
    if (!block || typeof block !== 'object') {
      return { title: fallbackTitle, labels: [], values: [] };
    }
    return {
      title: block.title || fallbackTitle,
      labels: Array.isArray(block.labels) ? block.labels : [],
      values: Array.isArray(block.values) ? block.values : []
    };
  }

  /**
   * @param {HTMLElement} rootEl
   * @param {object} stats 服务端 data
   * @param {function} ChartRef window.Chart
   */
  F.renderDashboard = function (rootEl, stats, ChartRef) {
    rootEl.innerHTML = '';
    var row = document.createElement('div');
    row.className = 'row g-4 fp-dash-row';
    rootEl.appendChild(row);

    function mkCol(cls) {
      var col = document.createElement('div');
      col.className = cls;
      row.appendChild(col);
      return col;
    }

    var c1 = mkCol('col-lg-6');
    var c2 = mkCol('col-lg-6');
    var c3 = mkCol('col-lg-8');
    var c4 = mkCol('col-lg-4');

    var s = stats || {};
    /* LLM_SLOT:CHART_FALLBACK_STRINGS */
var a = safeBlock(s.radio_a, "您是否愿意参加满意度回访");
    var b = safeBlock(s.radio_b, "您对今日菜品满意吗");
    var m = safeBlock(s.multiselect, "口味、价格、卫生、排队、环境");
/* /LLM_SLOT:CHART_FALLBACK_STRINGS */

    [].push.apply(_instances, F.mountRadioPie(c1, a, ChartRef));
    [].push.apply(_instances, F.mountRadioBar(c2, b, ChartRef));
    [].push.apply(_instances, F.mountMultiBar(c3, m, ChartRef));
    F.mountTextSummary(c4, s.text || { title: '文本反馈', count: 0, recent: [] });
  };
})(typeof window !== 'undefined' ? window : this);
