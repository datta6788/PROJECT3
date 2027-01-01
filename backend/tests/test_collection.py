from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import create_engine

from app.core.config import AppConfig
from app.core.errors import DomainError
from app.db.models import Base
from app.repositories.sql import SQLRepository
from app.repositories.seed import seed_repository
from app.schemas.collection import CollectionSettings
from app.services.collection import CollectionService


@pytest.fixture
def collector(tmp_path):
    now = datetime(2026, 12, 30, 6, tzinfo=UTC)
    engine = create_engine(f'sqlite:///{tmp_path / "collection.sqlite"}')
    Base.metadata.create_all(engine)
    repo = SQLRepository(engine)
    repo.seed_once(seed_repository(now, ZoneInfo('Asia/Kolkata')))
    service = CollectionService(repo, AppConfig(jooble_api_key='test', storage='memory'), lambda: now, ZoneInfo('Asia/Kolkata'))
    service.fetch = lambda payload: {'jobs': [{'id': 123, 'title': 'Python Developer', 'company': 'Example', 'location': 'Hyderabad', 'link': 'https://in.jooble.org/jdp/123', 'snippet': '<p>Python role</p>'}]}
    yield service
    engine.dispose()


def test_collection_persists_and_deduplicates(collector):
    collector.execute(collector.begin())
    job = collector.repo.get_job('jooble-in-123')
    assert job.description == 'Python role'
    collector.execute(collector.begin())
    assert collector.repo.get_job(job.id).collected_at == job.collected_at
    fresh = SQLRepository(collector.repo.engine)
    assert fresh.get_job(job.id) == job
    assert fresh.get_collection()['requests'] == 4
    assert collector.status()['runs'][0]['added'] == 0


def test_cap_survives_recreation_and_resets_utc(collector):
    with collector.repo.transaction():
        data = collector.state()
        data['requests'] = 49
        collector.repo.save_collection(data)
    collector.execute(collector.begin())
    assert collector.status()['requests'] == 50
    with pytest.raises(DomainError):
        collector.begin()
    now = collector.clock()
    collector.clock = lambda: now + timedelta(days=1)
    assert collector.status()['requests'] == 0


def test_failed_request_counts_and_preserves_jobs(collector):
    def fail(payload):
        raise DomainError(502, 'Provider unavailable')
    collector.fetch = fail
    collector.execute(collector.begin())
    assert collector.status()['requests'] == 1
    assert collector.status()['runs'][0]['outcome'] == 'Provider unavailable'
    assert len(collector.repo.list_jobs()) == 10


def test_schedule_interval_window_and_stop(collector):
    collector.configure(CollectionSettings(scheduled=True))
    first = collector.begin(automatic=True)
    assert first
    with pytest.raises(DomainError):
        collector.begin()
    collector.execute(first)
    assert collector.begin(automatic=True) is None
    collector.stop()
    assert collector.status()['settings']['scheduled'] is False
    assert collector.begin(automatic=True) is None
    assert collector.in_window(CollectionSettings(start_time='22:00', stop_time='06:00')) is False


def test_stop_before_request_and_filter_payload(collector):
    calls = []
    collector.repo.save_settings(collector.repo.get_settings().model_copy(update={'roles': 'Data Analyst'}))
    collector.configure(CollectionSettings( location='Pune', minimum_salary=50000, radius='16', max_pages=1))
    collector.fetch = lambda payload: calls.append(payload) or {'jobs': []}
    run = collector.begin()
    collector.stop()
    collector.execute(run)
    assert calls == []
    collector.execute(collector.begin())
    assert calls[0]['keywords'] == 'Data Analyst'
    assert calls[0]['location'] == 'Pune'
    assert calls[0]['salary'] == 50000
    assert calls[0]['radius'] == '16'


@pytest.mark.parametrize('automatic', [False, True])
def test_latest_saved_keywords_override_legacy_settings(collector, automatic):
    collector.configure(CollectionSettings(scheduled=True, max_pages=1))
    with collector.repo.transaction():
        data = collector.state()
        data['settings']['keywords'] = 'Old collection keywords'
        collector.repo.save_collection(data)
    calls = []
    collector.fetch = lambda payload: calls.append(payload) or {'jobs': []}
    for roles in ['AI Engineer', 'ML Engineer']:
        collector.repo.save_settings(collector.repo.get_settings().model_copy(update={'roles': roles}))
        run = collector.begin(automatic=automatic)
        # Changes after a run starts belong to the next run.
        collector.repo.save_settings(collector.repo.get_settings().model_copy(update={'roles': 'Later edit'}))
        collector.execute(run)
        assert calls[-1]['keywords'] == roles
        assert collector.status()['runs'][0]['keywords'] == roles
        now = collector.clock()
        collector.clock = lambda now=now: now + timedelta(hours=1)
    assert 'keywords' not in collector.status()['settings']


def test_blank_preferences_do_not_spend_quota(collector):
    collector.repo.save_settings(collector.repo.get_settings().model_copy(update={'roles': ''}))
    with pytest.raises(DomainError, match='Save target roles'):
        collector.begin()
    assert collector.status()['requests'] == 0
