import * as crypto from 'node:crypto';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import { performance } from 'node:perf_hooks';
import { DatabaseSync } from 'node:sqlite';
import { MongoClient } from 'mongodb';
import * as mysql from 'mysql2/promise';
import { Pool } from 'pg';

const KEY = Buffer.from('0123456789abcdef0123456789abcdef', 'utf8');

function encryptToken(plaintext: string, aad: string): string {
  const iv = crypto.randomBytes(12);
  const cipher = crypto.createCipheriv('aes-256-gcm', KEY, iv);
  cipher.setAAD(Buffer.from(aad, 'utf8'));
  const encrypted = Buffer.concat([cipher.update(plaintext, 'utf8'), cipher.final()]);
  return Buffer.concat([iv, cipher.getAuthTag(), encrypted]).toString('base64');
}

function decryptToken(encoded: string, aad: string): string {
  const raw = Buffer.from(encoded, 'base64');
  const decipher = crypto.createDecipheriv('aes-256-gcm', KEY, raw.subarray(0, 12));
  decipher.setAAD(Buffer.from(aad, 'utf8'));
  decipher.setAuthTag(raw.subarray(12, 28));
  return Buffer.concat([decipher.update(raw.subarray(28)), decipher.final()]).toString('utf8');
}

async function bench(name: string, iterations: number, fn: () => Promise<void> | void) {
  const start = performance.now();
  for (let i = 0; i < iterations; i++) {
    await fn();
  }
  const elapsedMs = performance.now() - start;
  const avgMs = elapsedMs / iterations;
  console.log(`${name.padEnd(46)} | ${String(iterations).padStart(6)} ops | ${avgMs.toFixed(4)} ms/op`);
}

async function benchConcurrent(
  name: string,
  workers: number,
  opsPerWorker: number,
  fn: () => Promise<void> | void,
) {
  let errors = 0;
  const start = performance.now();
  await Promise.all(
    Array.from({ length: workers }, async () => {
      for (let i = 0; i < opsPerWorker; i++) {
        try {
          await fn();
        } catch {
          errors++;
        }
      }
    }),
  );
  const totalOps = workers * opsPerWorker;
  const elapsedMs = performance.now() - start;
  const avgMs = elapsedMs / totalOps;
  console.log(
    `${name.padEnd(46)} | ${String(totalOps).padStart(6)} ops | ${avgMs.toFixed(4)} ms/op | errors=${errors}`,
  );
}

async function main() {
  console.log('=== NestJS / Node.js Persistence Benchmarks ===');

  // 1. Crypto AEAD
  const encSample = encryptToken('ya29.nestjs_bench_token_payload', 'u1:google');
  await bench('Crypto_AES256GCM_Encrypt', 10000, () => {
    encryptToken('ya29.nestjs_bench_token_payload', 'u1:google');
  });
  await bench('Crypto_AES256GCM_Decrypt', 10000, () => {
    decryptToken(encSample, 'u1:google');
  });

  // 2. PostgreSQL 17
  if (process.env.POSTGRES_DSN) {
    const pool = new Pool({ connectionString: process.env.POSTGRES_DSN, max: 25 });
    await pool.query(
      `INSERT INTO users (id, email) VALUES ('nest-b-pg', 'nest-b-pg@epitech.eu') ON CONFLICT (id) DO NOTHING`,
    );
    await pool.query(
      `INSERT INTO workflows (id, user_id, name, definition)
       VALUES ('nest-b-pg-wf', 'nest-b-pg', 'Bench PG', '{"trigger":{"service":"google"}}'::jsonb)
       ON CONFLICT (id) DO NOTHING`,
    );

    const details = JSON.stringify({ duration_ms: 12, steps: 4 });
    await bench('Postgres_WriteExecutionLog', 200, async () => {
      await pool.query(
        `INSERT INTO execution_logs (workflow_id, status, steps_count, details) VALUES ($1, $2, $3, $4::jsonb)`,
        ['nest-b-pg-wf', 'success', 4, details],
      );
    });
    await benchConcurrent('Postgres_ConcurrentWrite (32 workers)', 32, 10, async () => {
      await pool.query(
        `INSERT INTO execution_logs (workflow_id, status, steps_count, details) VALUES ($1, $2, $3, $4::jsonb)`,
        ['nest-b-pg-wf', 'success', 4, details],
      );
    });
    await bench('Postgres_FindWorkflowsByTriggerService', 200, async () => {
      await pool.query(`SELECT id FROM workflows WHERE enabled = TRUE AND definition @> $1::jsonb`, [
        '{"trigger":{"service":"google"}}',
      ]);
    });

    await pool.query(`DELETE FROM users WHERE id = 'nest-b-pg'`);
    await pool.end();
  }

  // 3. MySQL 8.4
  if (process.env.MYSQL_DSN) {
    const pool = mysql.createPool({ uri: process.env.MYSQL_DSN, connectionLimit: 25 });
    await pool.execute(`INSERT IGNORE INTO users (id, email) VALUES ('nest-b-my', 'nest-b-my@epitech.eu')`);
    await pool.execute(
      `INSERT IGNORE INTO workflows (id, user_id, name, definition)
       VALUES ('nest-b-my-wf', 'nest-b-my', 'Bench MySQL', '{"trigger":{"service":"google"}}')`,
    );

    const details = JSON.stringify({ duration_ms: 12, steps: 4 });
    await bench('MySQL_WriteExecutionLog', 200, async () => {
      await pool.execute(
        `INSERT INTO execution_logs (workflow_id, status, steps_count, details) VALUES (?, ?, ?, ?)`,
        ['nest-b-my-wf', 'success', 4, details],
      );
    });
    await benchConcurrent('MySQL_ConcurrentWrite (32 workers)', 32, 10, async () => {
      await pool.execute(
        `INSERT INTO execution_logs (workflow_id, status, steps_count, details) VALUES (?, ?, ?, ?)`,
        ['nest-b-my-wf', 'success', 4, details],
      );
    });
    await bench('MySQL_FindWorkflowsByTriggerService', 200, async () => {
      await pool.execute(`SELECT id FROM workflows WHERE enabled = TRUE AND trigger_service = ?`, ['google']);
    });

    await pool.execute(`DELETE FROM users WHERE id = 'nest-b-my'`);
    await pool.end();
  }

  // 4. MongoDB 8
  if (process.env.MONGO_URI) {
    const client = new MongoClient(process.env.MONGO_URI, { maxPoolSize: 25 });
    await client.connect();
    const db = client.db('area_poc');
    await db.collection('workflows').updateOne(
      { _id: 'nest-b-mg-wf' as any },
      { $set: { user_id: 'nest-b-mg', enabled: true, definition: { trigger: { service: 'google' } } } },
      { upsert: true },
    );

    await bench('MongoDB_WriteExecutionLog', 200, async () => {
      await db.collection('execution_logs').insertOne({
        workflow_id: 'nest-b-mg-wf',
        status: 'success',
        steps_count: 4,
        details: { duration_ms: 12 },
        executed_at: new Date(),
      });
    });
    await benchConcurrent('MongoDB_ConcurrentWrite (32 workers)', 32, 10, async () => {
      await db.collection('execution_logs').insertOne({
        workflow_id: 'nest-b-mg-wf',
        status: 'success',
        steps_count: 4,
        details: { duration_ms: 12 },
        executed_at: new Date(),
      });
    });
    await bench('MongoDB_FindWorkflowsByTriggerService', 200, async () => {
      await db
        .collection('workflows')
        .find({ enabled: true, 'definition.trigger.service': 'google' })
        .toArray();
    });

    await db.collection('execution_logs').deleteMany({ workflow_id: 'nest-b-mg-wf' });
    await db.collection('workflows').deleteOne({ _id: 'nest-b-mg-wf' as any });
    await client.close();
  }

  // 5. SQLite (node:sqlite)
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'area-nest-bench-'));
  const sqliteDb = new DatabaseSync(path.join(tmpDir, 'bench.db'));
  sqliteDb.exec(`
    CREATE TABLE workflows (id TEXT PRIMARY KEY, enabled INTEGER DEFAULT 1, definition TEXT NOT NULL);
    CREATE TABLE execution_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, workflow_id TEXT, status TEXT, steps_count INTEGER, details TEXT);
  `);
  sqliteDb
    .prepare(`INSERT INTO workflows (id, definition) VALUES (?, ?)`)
    .run('wf1', JSON.stringify({ trigger: { service: 'google' } }));

  const insertLog = sqliteDb.prepare(
    `INSERT INTO execution_logs (workflow_id, status, steps_count, details) VALUES (?, ?, ?, ?)`,
  );
  const findWf = sqliteDb.prepare(
    `SELECT id FROM workflows WHERE enabled = 1 AND json_extract(definition, '$.trigger.service') = ?`,
  );
  const detailsStr = JSON.stringify({ duration_ms: 12, steps: 4 });

  await bench('SQLite_WriteExecutionLog', 200, () => {
    insertLog.run('wf1', 'success', 4, detailsStr);
  });
  await bench('SQLite_FindWorkflowsByTriggerService', 200, () => {
    findWf.all('google');
  });

  sqliteDb.close();
  fs.rmSync(tmpDir, { recursive: true, force: true });
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
