const { KEY, redis, jsonBody } = require('../lib/store');

module.exports = async (req, res) => {
    if (req.method !== 'POST') return res.status(405).json({ error: 'method not allowed' });
    const data = jsonBody(req);
    if (!data || typeof data.id !== 'string' || !['pending', 'done'].includes(data.status)) {
        return res.status(400).json({ error: 'bad request' });
    }
    try {
        const raw = await redis(['HGET', KEY, data.id]);
        if (raw) await redis(['HSET', KEY, data.id, JSON.stringify({ ...JSON.parse(raw), status: data.status })]);
        return res.status(200).json({ ok: true });
    } catch (e) {
        console.error(e);
        return res.status(503).json({ error: 'storage' });
    }
};
