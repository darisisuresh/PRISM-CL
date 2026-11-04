"""Auxiliary SQLite checkpoint/replay prototype, separate from the FL simulator.
No privacy accountant, authentication, distributed consensus, or secure aggregation.
"""
import sqlite3,json,hashlib,os
class Ledger:
 def __init__(self,path):
  self.db=sqlite3.connect(path)
  self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL')
  self.db.executescript("""
   CREATE TABLE IF NOT EXISTS rounds(id INTEGER PRIMARY KEY, model_hash TEXT, schema_hash TEXT, epoch INTEGER, committed INTEGER DEFAULT 0, output TEXT);
   CREATE TABLE IF NOT EXISTS updates(round_id INTEGER,site INTEGER,digest TEXT,payload TEXT,PRIMARY KEY(round_id,site));
  """)
 def begin(self,r,model_hash,schema_hash='schema-v1',epoch=1):
  old=self.db.execute('SELECT model_hash,schema_hash,epoch FROM rounds WHERE id=?',(r,)).fetchone()
  if old and old!=(model_hash,schema_hash,epoch):raise ValueError('round identity conflict')
  self.db.execute('INSERT OR IGNORE INTO rounds(id,model_hash,schema_hash,epoch) VALUES(?,?,?,?)',(r,model_hash,schema_hash,epoch));self.db.commit()
 def accept(self,r,site,payload,model_hash,schema_hash='schema-v1',epoch=1):
  row=self.db.execute('SELECT model_hash,schema_hash,epoch,committed FROM rounds WHERE id=?',(r,)).fetchone()
  if row is None or row[:3]!=(model_hash,schema_hash,epoch):raise ValueError('stale or incompatible update')
  raw=json.dumps(payload,separators=(',',':'));digest=hashlib.sha256(raw.encode()).hexdigest()
  old=self.db.execute('SELECT digest FROM updates WHERE round_id=? AND site=?',(r,site)).fetchone()
  if old:
   if old[0]!=digest:raise ValueError('conflicting replay')
   return False
  if row[3]:raise ValueError('round already committed')
  self.db.execute('INSERT INTO updates VALUES(?,?,?,?)',(r,site,digest,raw));self.db.commit();return True
 def commit(self,r,output,quorum=4,crash=None):
  if crash=='before_begin':os._exit(71)
  existing=self.db.execute('SELECT committed,output FROM rounds WHERE id=?',(r,)).fetchone()
  if existing and existing[0]:
   if json.loads(existing[1])!=output:raise ValueError('conflicting committed output')
   return False
  self.db.execute('BEGIN IMMEDIATE')
  count=self.db.execute('SELECT count(*) FROM updates WHERE round_id=?',(r,)).fetchone()[0]
  if count<quorum:self.db.rollback();raise ValueError('insufficient quorum')
  self.db.execute('UPDATE rounds SET output=?,committed=1 WHERE id=?',(json.dumps(output),r))
  if crash=='before_commit':os._exit(72)
  self.db.commit()
  if crash=='after_commit':os._exit(73)
 def recover(self,r):
  row=self.db.execute('SELECT committed,output FROM rounds WHERE id=?',(r,)).fetchone()
  return json.loads(row[1]) if row and row[0] else None
