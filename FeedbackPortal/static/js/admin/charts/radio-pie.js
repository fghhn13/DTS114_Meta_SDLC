/**
 * 单选模块 A：饼图渲染（独立脚本文件，与主页面解耦）
 *
 * 通过 window.FeedbackPortalCharts.mountRadioPie 暴露，由 chart-kit 统一调度。
 * 布局：固定高度容器 + maintainAspectRatio:false，减轻栅格 flex 触发的 resize 抖动。
 */
(function (W) {
  'use strict';
  var F = (W.FeedbackPortalCharts = W.FeedbackPortalCharts || {});

  /**
   * @returns {Array} Chart 实例数组，供上层 destroy
   */
  F.mountRadioPie = function (container, block, ChartRef) {
    var wrap = document.createElement('div');
    wrap.className = 'card shadow-sm';
    wrap.innerHTML =
      '<div class="card-header fw-semibold py-2"></div>' +
      '<div class="card-body p-2"></div>';
    wrap.querySelector('.card-header').textContent = block.title || '单选 A';
    var body = wrap.querySelector('.card-body');
    var host = document.createElement('div');
    host.className = 'fp-chart-host';
    var canvas = document.createElement('canvas');
    host.appendChild(canvas);
    body.appendChild(host);
    container.appendChild(wrap);

    var chart = new ChartRef(canvas, {
      type: 'pie',
      data: {
        labels: block.labels,
        datasets: [{
          data: block.values,
          backgroundColor: ['#6c757d', '#0d6efd']
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        resizeDelay: 200,
        plugins: {
          legend: { position: 'bottom' },
          title: { display: true, text: '占比分布' }
        }
      }
    });
    return [chart];
  };
})(typeof window !== 'undefined' ? window : this);
