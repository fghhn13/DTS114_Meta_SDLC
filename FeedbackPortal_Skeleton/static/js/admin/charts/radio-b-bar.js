/**
 * 单选模块 B：柱状图渲染（独立脚本文件）
 * 固定图表区高度，避免与邻列卡片等高联动导致 Chart 反复 resize。
 */
(function (W) {
  'use strict';
  var F = (W.FeedbackPortalCharts = W.FeedbackPortalCharts || {});

  F.mountRadioBar = function (container, block, ChartRef) {
    var wrap = document.createElement('div');
    wrap.className = 'card shadow-sm';
    wrap.innerHTML =
      '<div class="card-header fw-semibold py-2"></div>' +
      '<div class="card-body p-2"></div>';
    wrap.querySelector('.card-header').textContent = block.title || '单选 B';
    var body = wrap.querySelector('.card-body');
    var host = document.createElement('div');
    host.className = 'fp-chart-host';
    var canvas = document.createElement('canvas');
    host.appendChild(canvas);
    body.appendChild(host);
    container.appendChild(wrap);

    var chart = new ChartRef(canvas, {
      type: 'bar',
      data: {
        labels: block.labels,
        datasets: [{
          label: '人数',
          data: block.values,
          backgroundColor: '#198754'
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        resizeDelay: 200,
        plugins: {
          legend: { display: false },
          title: { display: true, text: '各选项人数' }
        },
        scales: {
          y: { beginAtZero: true, ticks: { stepSize: 1 } }
        }
      }
    });
    return [chart];
  };
})(typeof window !== 'undefined' ? window : this);
