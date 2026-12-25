import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { mockApplications, mockJobs, mockResponses, initialProfile, initialSettings } from './mockData';
import { addApplication, approveApplication, resolveAnswer, normalizeProfile, validateProfile, validateSettings } from './domain.mjs';
import type { Application, Engine, Profile, Response, Settings } from './types';

const prefix = 'wyj-demo-v1:';
function useSaved<T,>(key: string, fallback: T) {
  const [value, set] = useState<T>(() => { try { const raw = localStorage.getItem(prefix + key); return raw ? JSON.parse(raw) as T : fallback; } catch { return fallback; } });
  useEffect(() => { try {localStorage.setItem(prefix + key, JSON.stringify(value));} catch { /* storage unavailable */ } }, [key, value]);
  return [value, set] as const;
}

function useModel() {
  const [theme, setTheme] = useSaved<'light' | 'dark'>('theme', 'light');
  const [jobs] = useSaved('jobs', mockJobs);
  const [applications, setApplications] = useSaved<Application[]>('applications', mockApplications);
  const [responses, setResponses] = useSaved<Response[]>('responses', mockResponses);
  const [profile, setProfile] = useSaved<Profile>('profile', initialProfile);
  const [settings, setSettings] = useSaved<Settings>('settings', initialSettings);
  const [engines, setEngines] = useState({ collection: false, application: false });
  const [notice, setNotice] = useState('');
  useEffect(() => { document.documentElement.dataset.theme = theme; document.documentElement.style.colorScheme = theme; }, [theme]);
  useEffect(() => { if (!notice) return; const timer = window.setTimeout(() => setNotice(''), 3500); return () => window.clearTimeout(timer); }, [notice]);
  function startApplication(jobId: string) {
    if (!jobs.some(job => job.id === jobId)) return;
    if (applications.some(app => app.jobId === jobId)) {setNotice('Application already tracked.'); return;}
    const application: Application = {id: crypto.randomUUID(), jobId, status: 'ready', createdAt: new Date().toISOString()};
    setApplications(prev => addApplication(prev, application, jobs));
    setNotice('Added to application review queue.');
  }
  function provideAnswer(id: string, answer: string) {
    const current = applications.find(app => app.id === id);
    if (!current || resolveAnswer(current, answer) === current) return;
    setApplications(prev => prev.map(app => app.id === id ? resolveAnswer(app, answer) : app));
    setNotice('Answer saved. Application is ready for review.');
  }
  function approve(id: string, confirmed: boolean) {
    const current = applications.find(app => app.id === id);
    if (!current || current.status !== 'ready' || confirmed !== true) return;
    setApplications(prev => prev.map(app => app.id === id ? approveApplication(app, confirmed) : app));
    setNotice('Demo application marked applied. Nothing was submitted externally.');
  }
  function toggleEngine(engine: Engine) {
    setEngines(prev => ({...prev, [engine]: !prev[engine]}));
    setNotice(`${engine === 'collection' ? 'Collection' : 'Application'} engine control updated (simulation).`);
  }
  return {jobs, applications, responses, profile, settings, engines, theme, setTheme, notice, setNotice, startApplication, provideAnswer, approve, toggleEngine,
    markRead: (id: string) => setResponses(prev => prev.map(mail => mail.id === id ? {...mail, read:true} : mail)),
    saveProfile: (data: Profile) => {const normalized = normalizeProfile(data); const error = validateProfile(normalized); if (error) return error; setProfile(normalized); setNotice('Profile saved locally.'); return null;},
    saveSettings: (data: Settings) => {const error = validateSettings(data); if (error) return error; setSettings(data); setNotice('Preferences saved locally.'); return null;},
  };
}
const Store = createContext<ReturnType<typeof useModel> | null>(null);
export function StoreProvider({children}: {children: ReactNode}) {const model = useModel(); return <Store.Provider value={model}>{children}</Store.Provider>;}
export function useStore() {const store = useContext(Store); if (!store) throw new Error('Store provider missing'); return store;}
