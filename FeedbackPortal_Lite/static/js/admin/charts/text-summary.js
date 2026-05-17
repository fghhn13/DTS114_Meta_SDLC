/**
 * 文本反馈：DOM 列表展示（独立脚本文件，不依赖 Chart）
 */
(function (W) {
  'use strict';
  var F = (W.FeedbackPortalCharts = W.FeedbackPortalCharts || {});

  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  F.mountTextSummary = function (container, block) {
    var wrap = document.createElement('div');
    wrap.className = 'card shadow-sm border-info';
    var title = (block && block.title) ? block.title : '文本反馈';
    var recent = (block && Array.isArray(block.recent)) ? block.recent : [];
    var ul = recent
      .map(function (t) {
        return '<li class="list-group-item small text-break">' +
          escapeHtml(t) + '</li>';
      })
      .join('');

    wrap.innerHTML =
      '<div class="card-header fw-semibold">' + escapeHtml(title) + '</div>' +
      '<div class="card-body">' +
      '<p class="mb-2">累计答卷数：<strong>' +
      String((block && block.count) || 0) +
      '</strong></p>' +
      '<p class="small text-muted mb-2">最近 5 条文本摘要（截断展示）：</p>' +
      '<ul class="list-group list-group-flush">' +
      (ul || '<li class="list-group-item text-muted">暂无</li>') +
      '</ul></div>';

    container.appendChild(wrap);
    return [];
  };
})(typeof window !== 'undefined' ? window : this);
