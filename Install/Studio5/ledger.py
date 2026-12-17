"""Private local ledger. No credentials, media paths or dialogue in usage records."""
import hashlib
import os
import sqlite3
import stat
import threading
import time
from contextlib import closing


class LimitReached(Exception):
    pass


def private_dir(path):
    """Only for extension-owned directories, never for the user's media folder."""
    path.mkdir(mode=0o700, exist_ok=True, parents=True)
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if os.fstat(fd).st_uid != os.getuid():
            raise PermissionError('Not an owned directory')
        os.fchmod(fd, 0o700)
    finally:
        os.close(fd)


def private_file(path):
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        s = os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_nlink != 1:
            raise PermissionError('Not a private file')
        os.fchmod(fd, 0o600)
        return os.fdopen(fd, 'r+b')
    except BaseException:
        os.close(fd)
        raise


def film_id(src):
    st = src.stat()
    return hashlib.sha256(repr((str(src), st.st_size, st.st_mtime_ns)).encode()).hexdigest()[:24]


def tokens(u):
    if not isinstance(u, dict):
        return (0, 0, 0, 0)
    p, o = u.get('prompt_tokens'), u.get('completion_tokens')
    if any(type(x) is not int or not 0 <= x <= 10_000_000 for x in (p, o)) or p == 0:
        return (0, 0, 0, 0)
    details = u.get('prompt_tokens_details')
    c = details.get('cached_tokens', 0) if isinstance(details, dict) else 0
    return (p, c if type(c) is int and 0 <= c <= p else 0, o, 1)


class Ledger:
    def __init__(self, root):
        self.root = root
        self.dir = root/'Library5'
        private_dir(self.dir)
        self.file = self.dir/'usage.sqlite'
        private_file(self.file).close()
        with closing(self.db()) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS films(id TEXT PRIMARY KEY,title TEXT,terms TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS folders(name TEXT PRIMARY KEY,film TEXT,used REAL);
            CREATE TABLE IF NOT EXISTS metrics(film TEXT,model TEXT,state TEXT,p INTEGER,c INTEGER,o INTEGER,known INTEGER,ts REAL);
            CREATE TABLE IF NOT EXISTS settings(id TEXT PRIMARY KEY,val TEXT);
            CREATE TABLE IF NOT EXISTS holds(id INTEGER PRIMARY KEY,film TEXT,amount INTEGER,ts REAL);
            CREATE INDEX IF NOT EXISTS film_usage ON metrics(film);
            CREATE INDEX IF NOT EXISTS film_holds ON holds(film);
            """)

    def db(self):
        for suffix in ('', '-wal', '-shm', '-journal'):
            if self.file.with_name(self.file.name+suffix).is_symlink():
                raise PermissionError('Unsafe database path')
        return sqlite3.connect(self.file, timeout=5, isolation_level=None)

    def statement(self, sql, *args):
        with closing(self.db()) as db:
            return db.execute(sql, args).fetchall()

    def value(self, sql, *args, default=''):
        data = self.statement(sql, *args)
        return data[0][0] if data else default

    def film(self, src):
        key = film_id(src)
        self.statement('INSERT OR IGNORE INTO films(id,title) VALUES(?,?)', key, '影片 '+key[:8])
        return key

    def terms(self, key):
        return self.value('SELECT terms FROM films WHERE id=?', key)

    def save_terms(self, key, text):
        if len(text) > 2500:
            raise ValueError('词典请控制在 2500 字以内。')
        self.statement('UPDATE films SET terms=? WHERE id=?', text.strip(), key)

    def touch(self, folder, film):
        self.statement('INSERT OR REPLACE INTO folders VALUES(?,?,?)', folder, film, time.time())

    def setting(self, key, default):
        return self.value('SELECT val FROM settings WHERE id=?', key, default=default)

    def save(self, key, v):
        self.statement('INSERT OR REPLACE INTO settings VALUES(?,?)', key, str(v))

    def reserve(self, film, cents, amount):
        # All amounts are in tenths of a microdollar. Serialize concurrent workers.
        if type(cents) is not int or cents not in (0, 25, 50, 100, 200, 500, 1000):
            raise LimitReached('请选择有效的本片预算。')
        if type(amount) is not int or amount <= 0:
            raise LimitReached('请求预算异常，已停止。')
        with closing(self.db()) as db:
            db.execute('BEGIN IMMEDIATE')
            spent = db.execute('SELECT coalesce(sum(4*p-3*c+16*o),0) FROM metrics WHERE film=?',
                               (film,)).fetchone()[0]
            held = db.execute('SELECT coalesce(sum(amount),0) FROM holds WHERE film=?',
                              (film,)).fetchone()[0]
            if spent + held + amount > cents * 100_000:
                raise LimitReached('本片预算不足，已暂停。包含未确认预留，可调高预算后继续。')
            now = time.time()
            recent = db.execute('SELECT count(*) FROM holds WHERE ts>?', (now-60,)).fetchone()[0]
            if recent >= 60:
                raise LimitReached('本机请求过于频繁，请等待一分钟再继续。')
            ticket = db.execute('INSERT INTO holds(film,amount,ts) VALUES(?,?,?)',
                                (film, amount, now)).lastrowid
            db.commit()
            return ticket

    def record(self, film, model, u, state, ticket=None):
        p, c, o, known = tokens(u)
        with closing(self.db()) as db:
            db.execute('BEGIN IMMEDIATE')
            if ticket is not None:
                # Unknown results retain their full reservation across restarts.
                if known or state in ('http400', 'http401', 'http403', 'http404', 'http429'):
                    db.execute('UPDATE holds SET amount=0 WHERE id=? AND film=?', (ticket, film))
            db.execute('INSERT INTO metrics VALUES(?,?,?,?,?,?,?,?)',
                       (film, model, state, p, c, o, known, time.time()))
            db.execute('DELETE FROM holds WHERE amount=0 AND ts<?', (time.time()-120,))
            db.commit()

    def stats(self):
        rows = self.statement("""SELECT f.id,f.title,count(m.film),coalesce(sum(p),0),
            coalesce(sum(c),0),coalesce(sum(o),0),coalesce(sum(1-known),0),
            coalesce(sum(state!='ok'),0),
            (SELECT coalesce(sum(amount),0) FROM holds h WHERE h.film=f.id) AS reserved
            FROM films f LEFT JOIN metrics m ON m.film=f.id GROUP BY f.id
            HAVING count(m.film)>0 OR reserved>0 ORDER BY max(ts) DESC""")
        return [dict(id=i, title=t, requests=n, input=p, cached=c, output=o, unknown=u,
                     errors=e, usd=(4*p-3*c+16*o)/10_000_000, reserved=h/10_000_000)
                for i,t,n,p,c,o,u,e,h in rows]


class Budget:
    """One receipt per actual attempt, even while a previous seek is settling."""
    def __init__(self, db, film, model, cents, refresh):
        self.db, self.film, self.model = db, film, model
        self.cents, self.refresh = cents, refresh
        self.local = threading.local()

    def reserve(self, data, size):
        if self.model != 'gpt-4.1-mini' or data['model'] != self.model:
            raise LimitReached('未知模型费率，请检查设置。')
        # Intentionally overestimate using UTF-8 byte count plus framing allowance.
        amount = (size + 1024)*4 + data['max_completion_tokens']*16
        self.local.ticket = self.db.reserve(self.film, self.cents, amount)

    def __call__(self, report, state):
        self.db.record(self.film, self.model, report, state, self.local.ticket)
        self.local.ticket = None
        self.refresh()
