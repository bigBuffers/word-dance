from types import SimpleNamespace

from wd.services import site_metrics


def test_site_metrics_keep_only_recent_timings_without_paths_or_user_identifiers(tmp_path, monkeypatch):
    monkeypatch.setattr(site_metrics, 'host_stats', lambda cfg: {})
    tick = [1000]
    monkeypatch.setattr(site_metrics, 'time', SimpleNamespace(monotonic=lambda: tick[0]))
    metrics = site_metrics.SiteMetrics()
    images = tmp_path / 'images'
    images.mkdir()
    (images / 'fixture.svg').write_bytes(b'fixture')
    (images / 'external').symlink_to(tmp_path / 'outside')
    (tmp_path / 'outside').write_bytes(b'private')
    cfg = SimpleNamespace(data_dir=tmp_path, images_dir=images, audio_dir=tmp_path / 'audio')
    assert metrics.report(cfg)['api_p95_ms'] is None
    metrics.observe(500, 999)
    tick[0] += 901
    for index in range(1, 21):
        metrics.observe(503 if index == 19 else 404 if index == 20 else 200, index)
    assert metrics.report(cfg) == dict(api_requests=20, api_errors=1, api_p95_ms=19, images_bytes=7, audio_bytes=0)
    for _ in range(4100):
        metrics.observe(200, 3)
    assert metrics.report(cfg)['api_requests'] == 4096
    assert metrics.report(cfg)['api_errors'] == 0
