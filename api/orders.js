const { randomUUID } = require('node:crypto');
const { KEY, redis, jsonBody } = require('../lib/store');

const text = (value, max) => String(value ?? '').trim().slice(0, max);

module.exports = async (req, res) => {
    res.setHeader('Cache-Control', 'no-store');
    try {
        if (req.method === 'GET') {
            const orders = (await redis(['HVALS', KEY])).map(v => JSON.parse(v));
            return res.status(200).json(orders.sort((a, b) => a.createdAt - b.createdAt));
        }
        if (req.method === 'POST') {
            const data = jsonBody(req);
            const table = Number(data?.tableNum);
            const items = text(data?.items, 200);
            if (!Number.isInteger(table) || table < 1 || table > 5 || !items) {
                return res.status(400).json({ error: 'bad request' });
            }
            const order = {
                id: randomUUID(),
                tableNum: table,
                items,
                nickname: text(data.nickname, 30),
                note: text(data.note, 100),
                status: 'pending',
                createdAt: Date.now()
            };
            await redis(['HSET', KEY, order.id, JSON.stringify(order)]);
            return res.status(201).json({ ok: true });
        }
        return res.status(405).json({ error: 'method not allowed' });
    } catch (e) {
        console.error(e);
        return res.status(503).json({ error: 'storage' });
    }
};
