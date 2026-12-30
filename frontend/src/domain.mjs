export const dayKey = (value, timeZone) => {
  if (timeZone) {
    const parts = new Intl.DateTimeFormat('en-CA', {timeZone, year:'numeric', month:'2-digit', day:'2-digit'}).formatToParts(new Date(value));
    const component = name => parts.find(part => part.type === name)?.value;
    return [component('year'), component('month'), component('day')].join('-');
  }
  const day = new Date(value);
  return [day.getFullYear(), String(day.getMonth() + 1).padStart(2, '0'), String(day.getDate()).padStart(2, '0')].join('-');
};

export const dailyStats = (jobs, applications, responses, now = new Date()) => {
  const today = dayKey(now);
  const todaysJobs = jobs.filter(job => dayKey(job.collectedAt) === today);
  const todayApps = applications.filter(app => dayKey(app.createdAt) === today);
  const todayResponses = responses.filter(response => dayKey(response.receivedAt) === today);
  return {
    jobs: todaysJobs.length,
    applied: applications.filter(app => app.status === 'applied' && app.appliedAt && dayKey(app.appliedAt) === today).length,
    pending: todayApps.filter(app => app.status !== 'applied').length,
    newResponses: todayResponses.filter(response => !response.read).length,
    todaysResponses: todayResponses.length,
  };
};

const matchesSearch = (search, ...values) => {
  const normalize = value => String(value ?? '').trim().replace(/\s+/g, ' ').toLowerCase();
  return normalize(values.join(' ')).includes(normalize(search));
};

export function filterJobs(jobs, search = '', day = '', timeZone) {
  return jobs.filter(job =>
    (!day || dayKey(job.collectedAt, timeZone) === day) &&
    matchesSearch(search, job.title, job.company, job.location, ...job.skills),
  );
}

export function filterApplications(applications, jobs, search = '', filter = 'All statuses') {
  const statuses = { Completed: 'applied', Pending: 'pending', 'Ready for review': 'ready', Approved: 'approved' };
  const jobById = new Map(jobs.map(job => [job.id, job]));
  return applications.filter(app => {
    const job = jobById.get(app.jobId);
    return (filter === 'All statuses' || statuses[filter] === app.status) &&
      matchesSearch(search, job?.title, job?.company);
  });
}

// Every received email must remain individually reachable, including
// subsequent messages for the same application. Awaiting applications get
// one row without a response.
export function responseRows(applications, jobs, responses, search = '', filter = 'All') {
  const jobById = new Map(jobs.map(job => [job.id, job]));
  const rows = applications.filter(app => app.status === 'applied').flatMap(application => {
    const job = jobById.get(application.jobId);
    const messages = responses.filter(response => response.applicationId === application.id)
      .sort((a, b) => b.receivedAt.localeCompare(a.receivedAt));
    return messages.length
      ? messages.map(response => ({ application, job, response }))
      : [{ application, job, response: undefined }];
  });
  return rows.filter(({job, response}) =>
    (filter === 'All' || (filter === 'Received' && !!response) || (filter === 'Awaiting response' && !response)) &&
    matchesSearch(search, job?.title, job?.company, response?.subject, response?.sender),
  );
}

export function addApplication(applications, application, jobs) {
  if (!jobs.some(job => job.id === application.jobId) ||
      applications.some(app => app.jobId === application.jobId || app.id === application.id) ||
      application.status !== 'ready') return applications;
  return [...applications, application];
}

export const resolveAnswer = (application, answer) => {
  if (application.status !== 'pending' || !answer.trim()) return application;
  return { ...application, answer: answer.trim(), status: 'ready' };
};

export const approveApplication = (application, confirmed, now = new Date()) => {
  if (application.status !== 'ready' || confirmed !== true) return application;
  return { ...application, status: 'approved', approvedAt: now.toISOString(), appliedAt: null };
};

export function isResumeFilename(filename) {
  return /\.(pdf|docx?)$/i.test(filename);
}

export function normalizeProfile(profile) {
  return Object.fromEntries(Object.entries(profile).map(([key, value]) => [key, value.trim()]));
}

// Profile drafts can be incomplete; validate optional values only when entered.
export function validateProfile(profile) {
  if (profile.email && !/^[^\s@]+@[^\s@]+$/.test(profile.email)) return 'Enter a valid email address.';
  if (profile.graduationYear && !/^\d{4}$/.test(profile.graduationYear)) return 'Enter a four-digit graduation year.';
  for (const [key, label] of [['linkedin', 'LinkedIn'], ['github', 'GitHub'], ['portfolio', 'Portfolio']]) {
    if (!profile[key]) continue;
    try {
      const url = new URL(profile[key]);
      if (!['http:', 'https:'].includes(url.protocol) || !url.hostname) return `Enter a valid HTTP or HTTPS ${label} link.`;
    } catch {
      return `Enter a valid HTTP or HTTPS ${label} link.`;
    }
  }
  if (profile.resumeName && !isResumeFilename(profile.resumeName)) return 'Select a PDF or Word document.';
  return null;
}

const validTime = value => /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(value);
export function validateSettings(settings) {
  if (!Number.isInteger(settings.dailyLimit) || settings.dailyLimit < 1 || settings.dailyLimit > 1000) {
    return 'Enter a whole-number daily collection limit between 1 and 1000.';
  }
  if (settings.collectionScheduled && !validTime(settings.collectionTime)) return 'Choose a valid job collection activation time.';
  if (settings.applicationScheduled && !validTime(settings.applicationTime)) return 'Choose a valid application activation time.';
  return null;
}
