// 주문 저장소: Vercel Marketplace 의 Upstash Redis (REST)
const KEY = 'party2026:orders';

async function redis(command) {
    const url = process.env.KV_REST_API_URL || process.env.UPSTASH_REDIS_REST_URL;
    const token = process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN;
    if (!url || !token) throw new Error('저장소가 연결되지 않았습니다');
    const res = await fetch(url, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify(command)
    });
    if (!res.ok) throw new Error(`저장소 오류 ${res.status}`);
    return (await res.json()).result;
}

// JSON 요청만 받는다 (다른 웹사이트의 폼 전송 차단)
function jsonBody(req) {
    if (!String(req.headers['content-type'] || '').startsWith('application/json')) return null;
    try {
        const body = req.body;
        return body && typeof body === 'object' && !Array.isArray(body) ? body : null;
    } catch (e) {
        return null;
    }
}

module.exports = { KEY, redis, jsonBody };
