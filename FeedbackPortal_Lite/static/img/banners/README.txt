反馈页横幅图片目录
==================
- 默认使用 feedback-banner.svg（矢量占位，可替换为同名或改模板中的文件名）。
- 可放入 JPG/PNG/WebP 等，建议宽度 >= 960px、宽高比约 3:1，便于 object-fit: cover 裁切。
- 模板：templates/public_feedback.html 中 url_for('static', filename='img/banners/...')
- Docker：docker-compose 已挂载本目录到容器内 /app/static/img/banners，换图后通常只需重启 web 或强刷页面，无需 rebuild。
