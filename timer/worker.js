// Exact-time timer for the daily video and the Instagram Reel (Cloudflare Worker, free plan).
// GitHub's own timer often starts hours late. This one tells GitHub "start now" at the right minute.
//
// Cron triggers to add (UTC):   33 18 * * *   makes the daily video       12:03 am India
//                               3 13 * * *    posts the Reel, Mon-Fri      6:33 pm India
//                               33 5 * * *    posts the Reel, Sat-Sun     11:03 am India
// On Saturday and Sunday the 13:03 start looks after the weekend story: live at 7:00 pm India, then its first half on Instagram.
// Secret to add: GITHUB_TOKEN = a fine-grained GitHub key for this one repo, permission "Actions: Read and write".
const REPO = 'OWNER/REPO';

const JOBS = {
  '33 18 * * *': { file: 'daily-short.yml', inputs: { source: 'timer' }, days: [0, 1, 2, 3, 4, 5, 6] },
  '3 13 * * *': { file: 'instagram.yml', inputs: { when: 'next in queue' }, days: [1, 2, 3, 4, 5], other: { file: 'weekend.yml', inputs: {} } },
  '33 5 * * *': { file: 'instagram.yml', inputs: { when: 'next in queue' }, days: [0, 6] },
};

const github = (env, path, options = {}) =>
  fetch(`https://api.github.com/repos/${REPO}/${path}`, {
    ...options,
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: 'application/vnd.github+json',
      'User-Agent': 'daily-video-timer',
    },
  });

async function start(env, job, wait) {
  let last = '';
  for (let attempt = 0; attempt < 3; attempt++) {
    if (attempt) await wait(20000);
    let r;
    try {
      r = await github(env, `actions/workflows/${job.file}/dispatches`, {
        method: 'POST', body: JSON.stringify({ ref: 'main', inputs: job.inputs }),
      });
    } catch (e) { throw new Error(`no answer from GitHub, not retried so nothing starts twice: ${e.message}`); }
    if (r.ok) return console.log(`started ${job.file}`);
    last = `GitHub answered ${r.status}`;
    if (r.status < 500 && r.status !== 429) break;          // a wrong key or name will not fix itself
  }
  throw new Error(`${job.file} not started: ${last}`);
}

export default {
  async scheduled(controller, env) {
    const job = JOBS[controller.cron];
    if (!job) throw new Error(`unknown cron: ${controller.cron}`);
    const today = job.days.includes(new Date(controller.scheduledTime).getUTCDay()) ? job : job.other;
    if (!today) return console.log('not a day for this job');
    await start(env, today, (ms) => new Promise((ok) => setTimeout(ok, ms)));
  },

  // Opening the Worker's address only checks the setup. It never starts anything.
  async fetch(request, env) {
    if (new URL(request.url).pathname !== '/') return new Response('Not found', { status: 404 });
    if (!env.GITHUB_TOKEN) return new Response('Timer: the GITHUB_TOKEN secret is missing.');
    const r = await github(env, 'actions/workflows/instagram.yml');
    return new Response(r.ok ? 'Timer: ready. GitHub accepts the key.' : `Timer: GitHub refused the key (${r.status}).`);
  },
};
