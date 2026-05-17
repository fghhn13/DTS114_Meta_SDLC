/**
 * 多选模块：横向条形图（独立脚本文件）
 * 横向条数目变化大，容器高度按标签数量估算，减少裁切与反复 reflow。
 */
(function (W) {
  'use strict';
  var F = (W.FeedbackPortalCharts = W.FeedbackPortalCharts || {});

  F.mountMultiBar = function (container, block, ChartRef) {
    var wrap = document.createElement('div');
    wrap.className = 'card shadow-sm';
    wrap.innerHTML =
      '<div class="card-header fw-semibold py-2"></div>' +
      '<div class="card-body p-2"></div>';
    wrap.querySelector('.card-header').textContent = block.title || '多选';
    var body = wrap.querySelector('.card-body');
    var host = document.createElement('div');
    host.className = 'fp-chart-host fp-chart-host--hbar';
    var labels = block.labels || [];
    var n = labels.length > 0 ? labels.length : 5;
    var h = Math.max(200, Math.min(420, 48 + n * 44));
    host.style.height = h + 'px';
    host.style.minHeight = h + 'px';
    host.style.maxHeight = '440px';
    var canvas = document.createElement('canvas');
    host.appendChild(canvas);
    body.appendChild(host);
    container.appendChild(wrap);

    var chart = new ChartRef(canvas, {
      type: 'bar',
      data: {
        labels: block.labels,
        datasets: [{
          label: '勾选次数',
          data: block.values,
          backgroundColor: '#fd7e14'
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        resizeDelay: 200,
        plugins: {
          legend: { display: false },
          title: { display: true, text: '各关注点被选次数' }
        },
        scales: {
          x: { beginAtZero: true, ticks: { stepSize: 1 } }
        }
      }
    });
    return [chart];
  };
})(typeof window !== 'undefined' ? window : this);
