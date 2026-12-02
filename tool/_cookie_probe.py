import sqlite3

p = r"C:\Users\<user>\AppData\Roaming\@deepseek-ai\dsh-desktop\Network\Cookies"
variants = [
    "file:" + p.replace("\\", "/") + "?immutable=1",
    "file:" + p + "?immutable=1",
    "file:///" + p.replace("\\", "/") + "?immutable=1",
]
con = None
for uri in variants:
    try:
        con = sqlite3.connect(uri, uri=True)
        con.execute("select 1 from cookies limit 1")
        print("OK:", uri)
        break
    except Exception as e:
        print("FAIL:", uri, "->", e)
        con = None

if con:
    cur = con.cursor()
    cur.execute("select count(*), sum(length(encrypted_value)), min(creation_utc), max(creation_utc) from cookies where name like 'dsh-auth-%'")
    r = cur.fetchone()
    import datetime
    def fmt(t):
        try: return datetime.datetime.fromtimestamp(t/1e6).strftime('%Y-%m-%d %H:%M')
        except Exception: return "?"
    print("dsh-auth count=%s bytes=%s first=%s last=%s" % (r[0], r[1], fmt(r[2] or 0), fmt(r[3] or 0)))
    cur.execute("select count(*) from cookies")
    print("all cookies:", cur.fetchone()[0])
    cur.execute("select host_key,count(*) from cookies group by host_key order by 2 desc limit 6")
    print("hosts:", cur.fetchall())
    cur.execute("select name,length(encrypted_value) from cookies where name like 'dsh-auth-%' order by creation_utc desc limit 3")
    print("newest:", cur.fetchall())
    con.close()
