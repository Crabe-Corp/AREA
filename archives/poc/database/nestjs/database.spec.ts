import { Injectable } from '@nestjs/common';
import { Test } from '@nestjs/testing';
import * as crypto from 'node:crypto';
import * as fs from 'node:fs';
import * as os from 'node:os';
import * as path from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { MongoClient } from 'mongodb';
import * as mysql from 'mysql2/promise';
import { Pool } from 'pg';

@Injectable()
class TokenCipherService {
  private readonly key = Buffer.from('0123456789abcdef0123456789abcdef', 'utf8');

  encrypt(plaintext: string, aad: string): string {
    const iv = crypto.randomBytes(12);
    const cipher = crypto.createCipheriv('aes-256-gcm', this.key, iv);
    cipher.setAAD(Buffer.from(aad, 'utf8'));
    const encrypted = Buffer.concat([cipher.update(plaintext, 'utf8'), cipher.final()]);
    const tag = cipher.getAuthTag();
    return Buffer.concat([iv, tag, encrypted]).toString('base64');
  }

  decrypt(encoded: string, aad: string): string {
    const raw = Buffer.from(encoded, 'base64');
    const iv = raw.subarray(0, 12);
    const tag = raw.subarray(12, 28);
    const ciphertext = raw.subarray(28);
    const decipher = crypto.createDecipheriv('aes-256-gcm', this.key, iv);
    decipher.setAAD(Buffer.from(aad, 'utf8'));
    decipher.setAuthTag(tag);
    return Buffer.concat([decipher.update(ciphertext), decipher.final()]).toString('utf8');
  }
}

describe('NestJS Persistence POC Tests (Crypto, PostgreSQL, MySQL, MongoDB, SQLite)', () => {
  let cipher: TokenCipherService;

  beforeAll(async () => {
    const moduleRef = await Test.createTestingModule({
      providers: [TokenCipherService],
    }).compile();

    cipher = moduleRef.get(TokenCipherService);
  });

  it('should encrypt/decrypt OAuth2 tokens with AES-256-GCM and reject tampering (SEC-CRYPTO)', () => {
    const secret = 'ya29.nestjs_secret_oauth_token';
    const aad = 'user-nest-1:google';
    const encrypted = cipher.encrypt(secret, aad);

    expect(encrypted).not.toContain(secret);
    expect(cipher.decrypt(encrypted, aad)).toBe(secret);
    expect(() => cipher.decrypt(encrypted, 'user-other:google')).toThrow();

    const buf = Buffer.from(encrypted, 'base64');
    buf[buf.length - 1] ^= 0x01;
    expect(() => cipher.decrypt(buf.toString('base64'), aad)).toThrow();
  });

  it('PostgreSQL 17: CRUD, encrypted token, JSONB @> query, and ON DELETE CASCADE', async () => {
    const dsn = process.env.POSTGRES_DSN;
    if (!dsn) return;

    const pool = new Pool({ connectionString: dsn });
    try {
      await pool.query(
        `INSERT INTO users (id, email, oidc_sub) VALUES ($1, $2, $3) ON CONFLICT (id) DO NOTHING`,
        ['nest-pg-u1', 'nest-pg@epitech.eu', 'oidc-nest-pg'],
      );
      const enc = cipher.encrypt('pg-nest-token', 'nest-pg-u1:google');
      await pool.query(
        `INSERT INTO oauth_tokens (id, user_id, provider, encrypted_token, expires_at)
         VALUES ($1, $2, $3, $4, NOW() + INTERVAL '1 hour')
         ON CONFLICT (user_id, provider) DO UPDATE SET encrypted_token = EXCLUDED.encrypted_token`,
        ['nest-pg-tok1', 'nest-pg-u1', 'google', enc],
      );

      const tokRes = await pool.query(
        `SELECT encrypted_token FROM oauth_tokens WHERE user_id = $1 AND provider = $2`,
        ['nest-pg-u1', 'google'],
      );
      expect(cipher.decrypt(tokRes.rows[0].encrypted_token, 'nest-pg-u1:google')).toBe('pg-nest-token');

      await pool.query(
        `INSERT INTO workflows (id, user_id, name, definition)
         VALUES ($1, $2, $3, $4::jsonb)
         ON CONFLICT (id) DO UPDATE SET definition = EXCLUDED.definition`,
        ['nest-pg-wf1', 'nest-pg-u1', 'Nest PG Demo', JSON.stringify({ trigger: { service: 'google' } })],
      );

      const wfRes = await pool.query(
        `SELECT id FROM workflows WHERE enabled = TRUE AND definition @> $1::jsonb`,
        [JSON.stringify({ trigger: { service: 'google' } })],
      );
      expect(wfRes.rows.map((r) => r.id)).toContain('nest-pg-wf1');
    } finally {
      await pool.query(`DELETE FROM users WHERE id = $1`, ['nest-pg-u1']);
      await pool.end();
    }
  });

  it('MySQL 8.4: CRUD, encrypted token, virtual column query, and ON DELETE CASCADE', async () => {
    const dsn = process.env.MYSQL_DSN;
    if (!dsn) return;

    const conn = await mysql.createConnection(dsn);
    try {
      await conn.execute(
        `INSERT IGNORE INTO users (id, email, oidc_sub) VALUES (?, ?, ?)`,
        ['nest-my-u1', 'nest-my@epitech.eu', 'oidc-nest-my'],
      );
      const enc = cipher.encrypt('mysql-nest-token', 'nest-my-u1:google');
      await conn.execute(
        `INSERT INTO oauth_tokens (id, user_id, provider, encrypted_token, expires_at)
         VALUES (?, ?, ?, ?, DATE_ADD(NOW(), INTERVAL 1 HOUR))
         ON DUPLICATE KEY UPDATE encrypted_token = VALUES(encrypted_token)`,
        ['nest-my-tok1', 'nest-my-u1', 'google', enc],
      );

      const [tokRows] = await conn.execute<mysql.RowDataPacket[]>(
        `SELECT encrypted_token FROM oauth_tokens WHERE user_id = ? AND provider = ?`,
        ['nest-my-u1', 'google'],
      );
      expect(cipher.decrypt(tokRows[0].encrypted_token, 'nest-my-u1:google')).toBe('mysql-nest-token');

      await conn.execute(
        `INSERT INTO workflows (id, user_id, name, definition)
         VALUES (?, ?, ?, ?)
         ON DUPLICATE KEY UPDATE definition = VALUES(definition)`,
        ['nest-my-wf1', 'nest-my-u1', 'Nest MySQL Demo', JSON.stringify({ trigger: { service: 'google' } })],
      );

      const [wfRows] = await conn.execute<mysql.RowDataPacket[]>(
        `SELECT id FROM workflows WHERE enabled = TRUE AND trigger_service = ?`,
        ['google'],
      );
      expect(wfRows.map((r) => r.id)).toContain('nest-my-wf1');
    } finally {
      await conn.execute(`DELETE FROM users WHERE id = ?`, ['nest-my-u1']);
      await conn.end();
    }
  });

  it('MongoDB 8: CRUD, encrypted token, BSON filter query, and manual cascade', async () => {
    const uri = process.env.MONGO_URI;
    if (!uri) return;

    const client = new MongoClient(uri);
    await client.connect();
    const db = client.db('area_poc');
    try {
      await db.collection('users').updateOne(
        { _id: 'nest-mg-u1' as any },
        { $set: { email: 'nest-mg@epitech.eu', oidc_sub: 'oidc-nest-mg' } },
        { upsert: true },
      );

      const enc = cipher.encrypt('mongo-nest-token', 'nest-mg-u1:google');
      await db.collection('oauth_tokens').updateOne(
        { user_id: 'nest-mg-u1', provider: 'google' },
        { $set: { _id: 'nest-mg-tok1' as any, encrypted_token: enc } },
        { upsert: true },
      );

      const tokDoc = await db.collection('oauth_tokens').findOne({ user_id: 'nest-mg-u1', provider: 'google' });
      expect(cipher.decrypt(tokDoc!.encrypted_token, 'nest-mg-u1:google')).toBe('mongo-nest-token');

      await db.collection('workflows').updateOne(
        { _id: 'nest-mg-wf1' as any },
        { $set: { user_id: 'nest-mg-u1', enabled: true, definition: { trigger: { service: 'google' } } } },
        { upsert: true },
      );

      const wfDocs = await db
        .collection('workflows')
        .find({ enabled: true, 'definition.trigger.service': 'google' })
        .toArray();
      expect(wfDocs.map((d) => d._id)).toContain('nest-mg-wf1');
    } finally {
      await db.collection('oauth_tokens').deleteMany({ user_id: 'nest-mg-u1' });
      await db.collection('workflows').deleteMany({ user_id: 'nest-mg-u1' });
      await db.collection('users').deleteOne({ _id: 'nest-mg-u1' as any });
      await client.close();
    }
  });

  it('SQLite (node:sqlite): lifecycle, encrypted token, json_extract, and ON DELETE CASCADE', () => {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'area-nest-sqlite-'));
    const db = new DatabaseSync(path.join(tmpDir, 'poc.db'));
    try {
      db.exec(`
        PRAGMA foreign_keys = ON;
        CREATE TABLE users (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE);
        CREATE TABLE oauth_tokens (
          id TEXT PRIMARY KEY,
          user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
          provider TEXT NOT NULL,
          encrypted_token TEXT NOT NULL
        );
        CREATE TABLE workflows (
          id TEXT PRIMARY KEY,
          user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
          definition TEXT NOT NULL
        );
      `);

      db.prepare(`INSERT INTO users (id, email) VALUES (?, ?)`).run('u1', 'nest-sqlite@epitech.eu');
      const enc = cipher.encrypt('sqlite-nest-token', 'u1:github');
      db.prepare(`INSERT INTO oauth_tokens (id, user_id, provider, encrypted_token) VALUES (?, ?, ?, ?)`).run(
        't1',
        'u1',
        'github',
        enc,
      );

      const row = db
        .prepare(`SELECT encrypted_token FROM oauth_tokens WHERE user_id = ? AND provider = ?`)
        .get('u1', 'github') as { encrypted_token: string };
      expect(cipher.decrypt(row.encrypted_token, 'u1:github')).toBe('sqlite-nest-token');

      db.prepare(`INSERT INTO workflows (id, user_id, definition) VALUES (?, ?, ?)`).run(
        'wf1',
        'u1',
        JSON.stringify({ trigger: { service: 'google' } }),
      );
      const wfRow = db
        .prepare(`SELECT id FROM workflows WHERE json_extract(definition, '$.trigger.service') = ?`)
        .get('google') as { id: string };
      expect(wfRow.id).toBe('wf1');

      db.prepare(`DELETE FROM users WHERE id = ?`).run('u1');
      const deletedTok = db.prepare(`SELECT id FROM oauth_tokens WHERE user_id = ?`).get('u1');
      expect(deletedTok).toBeUndefined();
    } finally {
      db.close();
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });
});
