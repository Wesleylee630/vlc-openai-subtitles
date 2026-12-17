"""Persist only usage counters, glossary, and cache ownership. No API credentials."""
import sqlite3,hashlib,os,time,json,threading
from pathlib import Path
from contextlib import closing
def film_id(src):
    st=src.stat()
    return hashlib.sha256(repr((str(src),st.st_size,st.st_mtime_ns)).encode()).hexdigest()[:24]

class Ledger:
    def __init__(self,root):
        self.root=root;self.dir=root/'Library5';self.dir.mkdir(exist_ok=True,parents=True)
        self.file=self.dir/'usage.sqlite'
        with closing(self.db()) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS films(id TEXT PRIMARY KEY,title TEXT,terms TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS folders(name TEXT PRIMARY KEY,film TEXT,used REAL);
            CREATE TABLE IF NOT EXISTS metrics(film TEXT,model TEXT,state TEXT,p INTEGER,c INTEGER,o INTEGER,known INTEGER,ts REAL);
            CREATE TABLE IF NOT EXISTS settings(id TEXT PRIMARY KEY,val TEXT);
            """)
    def db(self):return sqlite3.connect(self.file,timeout=5,isolation_level=None)
    def statement(self,sql,*args):
        with closing(self.db()) as db:return db.execute(sql,args).fetchall()
    def value(self,sql,*args,default=''):
        data=self.statement(sql,*args)
        return data[0][0] if data else default
    def film(self,src):
        key=film_id(src);self.statement('INSERT OR IGNORE INTO films(id,title) VALUES(?,?)',key,src.name)
        return key
    def terms(self,key):
        return self.value('SELECT terms FROM films WHERE id=?',key)
    def save_terms(self,key,text):
        if len(text)>2500:raise ValueError('词典请控制在 2500 字以内。')
        self.statement('UPDATE films SET terms=? WHERE id=?',text.strip(),key)
    def touch(self,folder,film):
        self.statement('INSERT OR REPLACE INTO folders VALUES(?,?,?)',folder,film,time.time())
    def setting(self,key,default):
        return self.value('SELECT val FROM settings WHERE id=?',key,default=default)
    def save(self,key,v):self.statement('INSERT OR REPLACE INTO settings VALUES(?,?)',key,str(v))
    def record(self,film,model,u,state):
        u=u or {}
        known=all(isinstance(u.get(k),int) for k in ('prompt_tokens','completion_tokens'))
        p=u.get('prompt_tokens',0) if known else 0
        c=min(p,(u.get('prompt_tokens_details') or {}).get('cached_tokens',0) or 0)
        o=u.get('completion_tokens',0) if known else 0
        self.statement('INSERT INTO metrics VALUES(?,?,?,?,?,?,?,?)',film,model,state,p,c,o,int(known),time.time())
    def stats(self):
        rows=self.statement("""SELECT f.id,f.title,count(*),sum(p),sum(c),sum(o),sum(1-known),sum(state!='ok')
            FROM metrics m JOIN films f ON m.film=f.id GROUP BY f.id ORDER BY max(ts) DESC""")
        return [dict(id=i,title=t,requests=n,input=p,cached=c,output=o,unknown=u,errors=e,
            usd=round(((p-c)*0.40+c*0.10+o*1.60)/1e6,7)) for i,t,n,p,c,o,u,e in rows]
