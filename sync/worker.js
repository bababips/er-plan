// er-plan sync — общие отметки для двух машин.
// KV: одно значение на комнату: {"marks":{"<key>":[ts,0|1]}}.
// ts — серверное время последнего изменения ключа; клиент сравнивает его со своим.
const ROOM_RE = /^[a-z0-9._-]{1,32}$/i;
const MAX_OPS = 2000;
const MAX_KEY = 200;

function j(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': 'no-store',
      'access-control-allow-origin': '*',
      'access-control-allow-methods': 'GET,POST,OPTIONS',
      'access-control-allow-headers': 'content-type',
    },
  });
}

function fail(msg, status = 400) {
  return j({ error: msg }, status);
}

async function readRoom(env, room) {
  const raw = await env.MARKS.get('room:' + room);
  if (!raw) return { marks: {} };
  let d;
  try {
    d = JSON.parse(raw);
  } catch (e) {
    return { marks: {} };
  }
  return { marks: (d && d.marks) || {} };
}

async function writeRoom(env, room, state) {
  await env.MARKS.put('room:' + room, JSON.stringify(state));
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== '/api/marks' && url.pathname !== '/api/health') {
      return fail('not found', 404);
    }
    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: { 'access-control-allow-origin': '*', 'access-control-allow-methods': 'GET,POST,OPTIONS', 'access-control-allow-headers': 'content-type', 'access-control-max-age': '86400' } });
    }
    if (url.pathname === '/api/health') return j({ ok: true });

    const room = (request.method === 'GET' ? url.searchParams.get('room') : null) || '';
    if (request.method === 'GET') {
      if (!ROOM_RE.test(room)) return fail('bad room');
      const st = await readRoom(env, room);
      return j({ room, server: Date.now(), marks: st.marks });
    }
    if (request.method !== 'POST') return fail('method', 405);

    let body;
    try {
      const text = await request.text();
      if (text.length > 400000) return fail('too large', 413);
      body = JSON.parse(text);
    } catch (e) {
      return fail('bad json');
    }
    const r = String(body.room || '');
    if (!ROOM_RE.test(r)) return fail('bad room');
    const ops = body.ops || {};
    const keys = Object.keys(ops);
    if (keys.length > MAX_OPS) return fail('too many ops', 413);

    // одна комната — одно значение: читаем, накладываем, пишем.
    // Двое игроков попадают в одну и ту же секунду редко; потерять при этом можно только
    // одновременную правку, не всю комнату.
    const st = await readRoom(env, r);
    const now = Date.now();
    let n = 0;
    for (const k of keys) {
      if (k.length > MAX_KEY) continue;
      const on = ops[k] ? 1 : 0;
      st.marks[k] = [now, on];
      n++;
    }
    if (n) await writeRoom(env, r, st);
    return j({ room: r, server: now, applied: n, marks: st.marks });
  },
};
