import sqlite3
conn = sqlite3.connect(r"C:\Users\Hp\claude-deneme\adg_muhasebe.db")
tables = conn.execute('SELECT name FROM sqlite_master WHERE type="table"').fetchall()
print([t[0] for t in tables])
conn.close()
