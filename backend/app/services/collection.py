"""Single-workspace collector with durable quota reservations and bounded runs."""
from datetime import UTC, datetime, timedelta
from html import unescape
import re
from threading import Event, Thread
from urllib.parse import quote, urlsplit
from uuid import uuid4

import httpx

from app.core.errors import DomainError
from app.schemas.collection import CollectionSettings
from app.schemas.jobs import Job


class CollectionService:
    def __init__(self, repo, config, clock, zone, fetch=None):
        self.repo, self.config, self.clock, self.zone = repo, config, clock, zone
        self.fetch = fetch or self.request
        self.shutdown = Event()
        self.thread = None

    def state(self):
        data = self.repo.get_collection()
        data.setdefault('settings', CollectionSettings().model_dump())
        # Older saved collection settings contained an independent keyword value.
        data['settings'] = {key: value for key, value in data['settings'].items() if key != 'keywords'}
        data.setdefault('requests', 0)
        data.setdefault('runs', [])
        today = self.clock().astimezone(UTC).date().isoformat()
        if data.get('day') != today:
            data.update(day=today, requests=0)
        return data

    def status(self):
        with self.repo.transaction():
            data = self.state()
            running = data.get('run') is not None
            return {**data, 'configured': bool(self.config.jooble_api_key), 'limit': 50,
                    'remaining': max(0, 50-data['requests']), 'running': running,
                    'timezone': self.zone.key}

    def configure(self, settings):
        with self.repo.transaction():
            data = self.state()
            data['settings'] = settings.model_dump()
            data['next_run'] = None
            self.repo.save_collection(data)
        return self.status()

    def in_window(self, settings):
        current = self.clock().astimezone(self.zone).strftime('%H:%M')
        start, stop = settings.start_time, settings.stop_time
        if start < stop:
            return start <= current < stop
        return current >= start or current < stop

    def begin(self, automatic=False):
        if not self.config.jooble_api_key:
            raise DomainError(409, 'Configure WYJ_JOOBLE_API_KEY on the backend.')
        if self.repo.storage != 'postgresql':
            raise DomainError(409, 'Start the PostgreSQL stack to collect jobs with a persistent request counter.')
        with self.repo.transaction():
            data = self.state()
            if data.get('run'):
                raise DomainError(409, 'Collection is already running.')
            if data['requests'] >= 50:
                raise DomainError(409, 'Daily request cap reached. Resets at midnight UTC.')
            settings = CollectionSettings(**data['settings'])
            if self.repo.get_settings().work_mode != 'Any':
                raise DomainError(409, 'Set work mode to Any. Jooble does not provide a structured work-mode field.')
            if automatic and (not settings.scheduled or not self.in_window(settings)):
                return None
            now = self.clock().astimezone(UTC)
            if automatic and data.get('next_run') and now < datetime.fromisoformat(data['next_run']):
                return None
            keywords = self.repo.get_settings().roles.strip()
            if not keywords:
                raise DomainError(422, 'Save target roles / keywords in Job preferences before collecting.')
            run = {'keywords': keywords, 'id': str(uuid4()), 'started': now.isoformat(), 'automatic': automatic,
                   'settings': settings.model_dump(), 'requests': 0, 'added': 0, 'updated': 0,
                   'skipped': 0, 'stop': False}
            data['run'] = run
            data['next_run'] = (now + timedelta(minutes=settings.interval_minutes)).isoformat()
            self.repo.save_collection(data)
            return run['id']

    def stop(self):
        with self.repo.transaction():
            data = self.state()
            # Stop also pauses automatic collection until explicitly re-enabled.
            data['settings']['scheduled'] = False
            if data.get('run'):
                data['run']['stop'] = True
            self.repo.save_collection(data)
        return self.status()

    def request(self, payload):
        key = quote(self.config.jooble_api_key.get_secret_value(), safe='')
        # Never propagate transport exceptions: the URL contains the secret key.
        try:
            with httpx.Client(timeout=20, follow_redirects=False) as client:
                response = client.post('https://in.jooble.org/api/' + key, json=payload)
            if response.status_code != 200:
                raise DomainError(502, f'Jooble returned HTTP {response.status_code}. Collection stopped.')
            body = response.json()
            if not isinstance(body, dict) or not isinstance(body.get('jobs'), list):
                raise ValueError()
            return body
        except DomainError:
            raise
        except Exception:
            raise DomainError(502, 'Jooble request failed or returned invalid data. Request remains counted.') from None

    def execute(self, run_id):
        outcome = 'completed'
        try:
            with self.repo.transaction():
                data = self.state()
                if not data.get('run') or data['run']['id'] != run_id:
                    return
                snapshot = data['run']['settings']
                settings = CollectionSettings(**{key: value for key, value in snapshot.items() if key != 'keywords'})
                keywords = data['run'].get('keywords', snapshot.get('keywords', ''))
            seen = set()
            for page in range(1, settings.max_pages+1):
                with self.repo.transaction():
                    data = self.state()
                    run = data.get('run')
                    if not run or run['id'] != run_id:
                        return
                    if self.shutdown.is_set() or run['stop']:
                        outcome = 'stopped'
                        break
                    current_settings = CollectionSettings(**data['settings'])
                    if run['automatic'] and (not current_settings.scheduled or not self.in_window(current_settings)):
                        outcome = 'schedule window ended'
                        break
                    if data['requests'] >= 50:
                        outcome = 'daily request cap reached'
                        break
                    prefs = self.repo.get_settings()
                    today = self.clock().astimezone(self.zone).date()
                    collected = sum(job.id.startswith('jooble-in-') and job.collected_at.astimezone(self.zone).date() == today for job in self.repo.list_jobs())
                    if collected >= prefs.daily_limit:
                        outcome = 'daily job limit reached'
                        break
                    data['requests'] += 1
                    run['requests'] += 1
                    self.repo.save_collection(data)
                payload = {'keywords': keywords, 'location': settings.location,
                           'radius': settings.radius, 'page': page, 'ResultOnPage': 20}
                if settings.minimum_salary:
                    payload['salary'] = settings.minimum_salary
                result = self.fetch(payload)
                rows = result['jobs']
                if not rows:
                    break
                fresh = 0
                with self.repo.transaction():
                    data = self.state()
                    run = data['run']
                    if run['stop'] or self.shutdown.is_set():
                        outcome = 'stopped'
                        break
                    for row in rows:
                        try:
                            identity = str(row['id'])
                            if identity in seen:
                                continue
                            seen.add(identity)
                            fresh += 1
                            if prefs.job_type != 'Any' and str(row.get('type', '')).casefold() != prefs.job_type.casefold():
                                run['skipped'] += 1
                                continue
                            # Jooble has no documented structured work-mode field.
                            # Preserve unknown values instead of guessing from descriptions.
                            if prefs.work_mode != 'Any':
                                run['skipped'] += 1
                                continue
                            existing = self.repo.get_job('jooble-in-' + identity)
                            if not existing and collected >= prefs.daily_limit:
                                continue
                            link = str(row.get('link', ''))
                            if urlsplit(link).scheme not in ('https', 'http') or not urlsplit(link).hostname:
                                raise ValueError()
                            title = str(row['title']).strip()
                            if not title:
                                raise ValueError()
                            job = Job(id='jooble-in-'+identity, title=title,
                                      company=str(row.get('company') or 'Not provided'),
                                      location=str(row.get('location') or 'Not provided'),
                                      type=str(row.get('type') or 'Not provided'), work_mode='Unknown',
                                      source='Jooble India', collected_at=existing.collected_at if existing else self.clock(),
                                      salary=str(row.get('salary') or 'Not disclosed'), experience='Not provided',
                                      description=unescape(re.sub(r'<[^>]+>', '', str(row.get('snippet') or ''))),
                                      skills=[], application_url=link)
                            self.repo.save_job(job)
                            run['updated' if existing else 'added'] += 1
                            collected += int(existing is None)
                        except (ValueError, KeyError, TypeError):
                            run['skipped'] += 1
                    self.repo.save_collection(data)
                if fresh == 0:
                    break
        except DomainError as error:
            outcome = error.detail
        except Exception:
            outcome = 'Collection failed. Check database availability and provider response.'
        finally:
            with self.repo.transaction():
                data = self.state()
                if data.get('run') and data['run']['id'] == run_id:
                    run = data.pop('run')
                    run.update(outcome=outcome, finished=self.clock().isoformat())
                    data['runs'] = [run, *data['runs']][:50]
                    self.repo.save_collection(data)

    def loop(self):
        while not self.shutdown.wait(5):
            try:
                run_id = self.begin(automatic=True)
                if run_id:
                    self.execute(run_id)
            except Exception:
                # A missing key, exhausted quota or unavailable DB is retried
                # on the next scheduler tick without issuing a provider request.
                continue

    def startup(self):
        # Deployment deliberately uses one Uvicorn process. Recover its old run.
        with self.repo.transaction():
            data = self.state()
            if data.get('run'):
                run = data.pop('run')
                run.update(outcome='interrupted by backend restart', finished=self.clock().isoformat())
                data['runs'] = [run, *data['runs']][:50]
                self.repo.save_collection(data)
        self.thread = Thread(target=self.loop, daemon=True)
        self.thread.start()

    def close(self):
        self.shutdown.set()
        if self.thread:
            self.thread.join(timeout=25)
