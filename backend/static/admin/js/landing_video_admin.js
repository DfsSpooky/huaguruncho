document.addEventListener('DOMContentLoaded', function () {
    const sourceSelect = document.getElementById('id_video_source');
    if (!sourceSelect) return;

    const youtubeUrlInput = document.getElementById('id_video_youtube_url');
    const autoplayCheckbox = document.getElementById('id_video_autoplay_muted');

    function findRow(fieldName) {
        return document.querySelector('.form-row.field-' + fieldName);
    }

    const rowYoutube = findRow('video_youtube_url');
    const rowFile = findRow('video_file');
    const rowPoster = findRow('video_poster_image');
    const rowDisplayMode = findRow('video_display_mode');
    const rowTitle = findRow('video_title');
    const rowSubtitle = findRow('video_subtitle');
    const rowAutoplay = findRow('video_autoplay_muted');
    const rowPreview = findRow('preview_video_player');

    function setRowVisible(row, visible) {
        if (!row) return;
        row.style.display = visible ? '' : 'none';
    }

    function extractYoutubeId(url) {
        if (!url) return null;
        try {
            const parsed = new URL(url.trim());
            const host = parsed.hostname.replace(/^www\.|^m\./, '').toLowerCase();
            let candidate = null;
            if (host === 'youtu.be') {
                candidate = parsed.pathname.split('/').filter(Boolean)[0] || null;
            } else if (host === 'youtube.com' || host === 'youtube-nocookie.com') {
                if (parsed.pathname === '/watch') {
                    candidate = parsed.searchParams.get('v');
                } else {
                    const parts = parsed.pathname.split('/').filter(Boolean);
                    if (parts.length >= 2 && ['embed', 'shorts', 'live', 'v'].includes(parts[0])) {
                        candidate = parts[1];
                    }
                }
            }
            return candidate && /^[A-Za-z0-9_-]{11}$/.test(candidate) ? candidate : null;
        } catch (e) {
            return null;
        }
    }

    function updateYoutubeHint() {
        if (!youtubeUrlInput) return;
        let hint = document.getElementById('hg-yt-live-hint');
        if (!hint) {
            hint = document.createElement('div');
            hint.id = 'hg-yt-live-hint';
            hint.style.cssText = 'margin-top:8px;max-width:460px;';
            youtubeUrlInput.parentNode.appendChild(hint);
        }
        if (sourceSelect.value !== 'youtube' || !youtubeUrlInput.value.trim()) {
            hint.innerHTML = '';
            return;
        }
        const vid = extractYoutubeId(youtubeUrlInput.value);
        if (vid) {
            hint.innerHTML =
                '<div style="display:flex;align-items:center;gap:12px;padding:10px 12px;border-radius:10px;background:#14171A;border:1px solid #2E3134;color:#fff;">' +
                '<img src="https://i.ytimg.com/vi/' + vid + '/hqdefault.jpg" alt="Miniatura YouTube" style="width:112px;height:63px;object-fit:cover;border-radius:6px;flex-shrink:0;" />' +
                '<div style="font-size:12px;line-height:1.4;">' +
                '<div style="color:#4ade80;font-weight:700;font-family:monospace;">✓ ENLACE VÁLIDO</div>' +
                '<div style="color:#cbd5e1;font-family:monospace;font-size:11px;">ID: ' + vid + '</div>' +
                '<div style="color:#94a3b8;font-size:11px;">Se usará carga diferida con youtube-nocookie.com</div>' +
                '</div></div>';
        } else {
            hint.innerHTML =
                '<div style="padding:8px 12px;border-radius:8px;background:#fef2f2;border:1px solid #fca5a5;color:#991b1b;font-size:12px;font-weight:600;">' +
                'No pudimos detectar el ID de YouTube. Usa un enlace como https://www.youtube.com/watch?v=... o https://youtu.be/...' +
                '</div>';
        }
    }

    function syncVisibility() {
        const mode = sourceSelect.value;
        const isActive = mode === 'youtube' || mode === 'file';
        setRowVisible(rowYoutube, mode === 'youtube');
        setRowVisible(rowFile, mode === 'file');
        setRowVisible(rowAutoplay, mode === 'file');
        setRowVisible(rowDisplayMode, isActive);
        setRowVisible(rowPoster, isActive);
        setRowVisible(rowTitle, isActive);
        setRowVisible(rowSubtitle, isActive);
        setRowVisible(rowPreview, isActive);
        if (autoplayCheckbox && mode !== 'file') {
            autoplayCheckbox.disabled = true;
        } else if (autoplayCheckbox) {
            autoplayCheckbox.disabled = false;
        }
        updateYoutubeHint();
    }

    sourceSelect.addEventListener('change', syncVisibility);
    if (youtubeUrlInput) {
        youtubeUrlInput.addEventListener('input', updateYoutubeHint);
    }
    syncVisibility();
});
