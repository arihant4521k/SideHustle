#!/usr/bin/env python3
"""
db_knowledge_base.py  -  build a Markdown "knowledge base" of every database on a MySQL server.

For each database and table it writes:
  * columns (type, nullable, key, default, example values taken from the sample)
  * primary key, indexes, foreign keys
  * min / max of indexed date columns (shows what period of data exists)
  * 10-20 random sample rows (the method used is stated for every table)
and, in README.md, an index of all databases/tables plus "possible join keys"
(column names shared between tables, useful when the DB has no foreign keys).

The output is meant to be pasted/attached to an AI assistant or read by a person
before writing queries.

Install once:   pip install pymysql
Run:            python db_knowledge_base.py --host 127.0.0.1 --user myuser
                (the password is asked for; or set the MYSQL_PWD environment variable)

Useful options:
  --rows 20                 sample rows per table (default 10)
  --only-db a,b             only these databases
  --exclude-db x,y          skip these databases
  --exclude-table "tmp_*"   skip tables by pattern (can be repeated)
  --single-file             write one big .md instead of one file per database
  --exact-counts            COUNT(*) every table (slow on big tables; default uses estimates)
  --no-mask                 do NOT mask personal data (see warning below)

SAFETY
  * The script only runs SELECT / SHOW / information_schema queries and sets the session
    to READ ONLY. A read-only database user is still recommended.
  * By default personal data (phones, e-mails, names, addresses, IFSC, account numbers...)
    is masked in the samples. With --no-mask the output contains real customer data:
    treat the files as confidential and do not upload them anywhere.
"""

import argparse
import datetime
import decimal
import fnmatch
import getpass
import json
import os
import random
import re
import sys

try:
    import pymysql
except ImportError:
    sys.exit("Missing dependency. Install it with:  pip install pymysql")

SYSTEM_DBS = {"information_schema", "mysql", "performance_schema", "sys"}
INT_TYPES = {"tinyint", "smallint", "mediumint", "int", "integer", "bigint"}
DATE_TYPES = {"date", "datetime", "timestamp"}
SMALL_TABLE_ROWS = 50_000          # up to this many rows: ORDER BY RAND() is fine
HEX = re.compile(r"[0-9a-fA-F]+")

# Column names that look like personal data (matched against the column name).
PII_COL = re.compile(
    r"phone|mobile|msisdn|e-?mail|address|pin_?code|ifsc|account_?(no|num)|aadh?aa?r|"
    r"(^|[^a-z])pan([^a-z]|$)|dob|birth|"
    r"(customer|user|client|borrower|applicant|holder|father|mother|spouse)[ _]?name|^name$|"
    r"client_?number|customer_?number|caller",
    re.I,
)
PHONE_IN_TEXT = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)")
EMAIL_IN_TEXT = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
KEEP_LEAF = re.compile(r"[\d.,/:\- +T]+")

# Column names too generic to be useful as "join key" hints.
GENERIC_NAMES = {
    "id", "v", "createdat", "updatedat", "date", "status", "name", "type", "ingestedat",
    "insertdate", "amount", "description", "notes", "time", "source", "remarks", "comment",
}


# ----------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------
def q(name):
    return "`" + str(name).replace("`", "``") + "`"


def fetch(cur, sql, params=None):
    cur.execute(sql, params or ())
    return cur.fetchall()


def human_size(b):
    if b is None:
        return "?"
    b = float(b)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if b < 1024 or unit == "TB":
            return f"{b:.0f} {unit}" if unit == "B" else f"{b:.1f} {unit}"
        b /= 1024


def md_escape(s):
    return str(s).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def norm_name(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


# ----------------------------------------------------------------------------
# masking / cleaning of sample values
# ----------------------------------------------------------------------------
def keep_edges(s, left=2, right=2):
    s = str(s)
    if len(s) <= left + right:
        return "X" * len(s)
    return s[:left] + "X" * (len(s) - left - right) + s[-right:]


def mask_number(s):
    """Mask a phone-like number but keep a +91 / 91 prefix so the stored format stays visible."""
    s = str(s)
    m = re.match(r"(\+?91[\s-]?)(?=[6-9]\d{9}$)", s)
    prefix = m.group(1) if m else ""
    return prefix + keep_edges(s[len(prefix):])


def mask_pii(text):
    if re.fullmatch(r"[+\d][\d\s,.+-]*", text):          # phone / number-like
        return mask_number(text)
    return " ".join((w[0] + "*" * (len(w) - 1)) if w else w for w in text.split(" "))


def scrub_text(text):
    text = EMAIL_IN_TEXT.sub("<email>", text)
    return PHONE_IN_TEXT.sub(lambda m: mask_number(m.group()), text)


def shrink_json(text):
    """JSON blob -> same structure with text values hidden (numbers/dates kept)."""
    try:
        obj = json.loads(text)
        if isinstance(obj, str):                          # double-encoded JSON
            obj = json.loads(obj)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, (dict, list)):
        return None

    def walk(o):
        if isinstance(o, dict):
            return {k: walk(v) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o[:3]]
        if isinstance(o, str):
            if o == "":
                return ""
            s = scrub_text(o)
            return s if KEEP_LEAF.fullmatch(s) else "<str>"
        return o

    return json.dumps(walk(obj), ensure_ascii=False)


def to_text(v):
    if isinstance(v, (bytes, bytearray)):
        try:
            return bytes(v).decode("utf-8")
        except UnicodeDecodeError:
            return f"<binary {len(v)} bytes>"
    return str(v)


def clean_cell(col, v, mask, maxlen):
    if v is None:
        return None
    pii = mask and bool(PII_COL.search(str(col)))
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float, decimal.Decimal)):
        if pii:
            return mask_number(str(v))
        return float(v) if isinstance(v, decimal.Decimal) else v
    t = to_text(v)
    if t == "":
        return ""
    if mask:
        if pii:
            t = mask_pii(t)
        else:
            shrunk = shrink_json(t) if t[0] in '{["' else None
            t = shrunk if shrunk is not None else scrub_text(t)
    if len(t) > maxlen + 20:                              # small overruns are kept whole
        t = t[:maxlen] + f"... (+{len(t) - maxlen} chars)"
    return t


# ----------------------------------------------------------------------------
# sampling
# ----------------------------------------------------------------------------
def _run(cur, sql, params=None):
    cur.execute(sql, params or ())
    cols = [d[0] for d in cur.description]
    return cols, list(cur.fetchall())


def _rand_order(cur, qt, n):
    return _run(cur, f"SELECT * FROM {qt} ORDER BY RAND() LIMIT {int(n)}")


def _first_rows(cur, qt, n):
    return _run(cur, f"SELECT * FROM {qt} LIMIT {int(n)}")


def _rand_pk(cur, qt, pk, dtype, n):
    """Random rows of a big table using index seeks on a single-column primary key."""
    cur.execute(f"SELECT MIN({q(pk)}), MAX({q(pk)}) FROM {qt}")
    lo, hi = cur.fetchone()
    if lo is None:
        return [], []
    if dtype in INT_TYPES:
        lo_i, hi_i = int(lo), int(hi)
        gen = lambda: random.randint(lo_i, hi_i)
    elif isinstance(lo, str) and isinstance(hi, str) and HEX.fullmatch(lo) and HEX.fullmatch(hi):
        w = max(len(lo), len(hi))                         # hex ids (e.g. Mongo ObjectId)
        lo_i, hi_i = int(lo.ljust(w, "0"), 16), int(hi.ljust(w, "f"), 16)
        gen = lambda: format(random.randint(lo_i, hi_i), f"0{w}x")
    else:
        raise ValueError("no random strategy for this key type")
    cols, rows, seen = [], [], set()
    for _ in range(n * 4):
        if len(rows) >= n:
            break
        cur.execute(f"SELECT * FROM {qt} WHERE {q(pk)} >= %s ORDER BY {q(pk)} LIMIT 1", (gen(),))
        r = cur.fetchone()
        if r and repr(r) not in seen:
            seen.add(repr(r))
            cols = [d[0] for d in cur.description]
            rows.append(r)
    return cols, rows


def get_sample(cur, db, table, n, est_rows, is_view, pk_cols, col_types):
    qt = f"{q(db)}.{q(table)}"
    attempts = []
    if not is_view:
        if est_rows is not None and est_rows <= SMALL_TABLE_ROWS:
            attempts.append(("random rows", lambda: _rand_order(cur, qt, n)))
        elif len(pk_cols) == 1:
            pk = pk_cols[0]
            attempts.append(("random rows (index seeks on primary key)",
                             lambda: _rand_pk(cur, qt, pk, col_types.get(pk), n)))
    attempts.append(("first rows only (not random: table is large or has no usable key)",
                     lambda: _first_rows(cur, qt, n)))
    last_err = None
    for i, (label, fn) in enumerate(attempts):
        try:
            cols, rows = fn()
            if rows or i == len(attempts) - 1:
                return label, cols, rows, None
        except Exception as exc:                          # timeout, permission, etc.
            last_err = f"{type(exc).__name__}: {exc}"
    return "error", [], [], last_err


# ----------------------------------------------------------------------------
# documenting one database
# ----------------------------------------------------------------------------
def document_database(cur, db, args):
    out = []
    info = {"tables": [], "cols": {}}

    tables = fetch(cur, """SELECT TABLE_NAME, TABLE_TYPE, ENGINE, TABLE_ROWS, DATA_LENGTH,
                                  INDEX_LENGTH, TABLE_COMMENT
                           FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s
                           ORDER BY TABLE_NAME""", (db,))
    columns = fetch(cur, """SELECT TABLE_NAME, COLUMN_NAME, COLUMN_TYPE, DATA_TYPE, IS_NULLABLE,
                                   COLUMN_KEY, COLUMN_DEFAULT, EXTRA, COLUMN_COMMENT
                            FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=%s
                            ORDER BY TABLE_NAME, ORDINAL_POSITION""", (db,))
    indexes = fetch(cur, """SELECT TABLE_NAME, INDEX_NAME, NON_UNIQUE, SEQ_IN_INDEX, COLUMN_NAME
                            FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=%s
                            ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX""", (db,))
    fks = fetch(cur, """SELECT TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_SCHEMA,
                               REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
                        FROM information_schema.KEY_COLUMN_USAGE
                        WHERE TABLE_SCHEMA=%s AND REFERENCED_TABLE_NAME IS NOT NULL""", (db,))

    cols_by, idx_by, fk_by = {}, {}, {}
    for r in columns:
        cols_by.setdefault(r[0], []).append(r[1:])
    for t, name, non_unique, seq, col in indexes:
        idx_by.setdefault(t, {}).setdefault(name, {"unique": not non_unique, "cols": []})["cols"].append(col)
    for t, col, rdb, rt, rc in fks:
        fk_by.setdefault(t, []).append(f"`{col}` -> `{rdb}`.`{rt}`.`{rc}`")

    n_tables = sum(1 for t in tables if t[1] != "VIEW")
    n_views = len(tables) - n_tables
    out.append(f"# Database `{db}`\n")
    out.append(f"{n_tables} tables, {n_views} views.\n")

    for i, (t, ttype, engine, est, dlen, ilen, comment) in enumerate(tables, 1):
        print(f"    [{i}/{len(tables)}] {db}.{t}", file=sys.stderr)
        is_view = ttype == "VIEW"
        est = int(est) if est is not None else None
        if any(fnmatch.fnmatch(t.lower(), p.lower()) for p in args.exclude_table):
            out.append(f"## {t}\n\n_Skipped (matched --exclude-table)._\n")
            info["tables"].append((t, "SKIPPED", est))
            continue

        col_rows = cols_by.get(t, [])
        col_types = {c[0]: c[2] for c in col_rows}
        pk_cols = [c[0] for c in col_rows if c[4] == "PRI"]
        lead_cols = {v["cols"][0] for v in idx_by.get(t, {}).values()}
        info["cols"][t] = [(c[0], c[0] in lead_cols) for c in col_rows]
        info["tables"].append((t, "VIEW" if is_view else "TABLE", est))

        exact = False
        if args.exact_counts and not is_view:
            try:
                cur.execute(f"SELECT COUNT(*) FROM {q(db)}.{q(t)}")
                est, exact = int(cur.fetchone()[0]), True
            except Exception:
                pass

        sample_label, s_cols, s_rows, err = get_sample(
            cur, db, t, args.rows, est, is_view, pk_cols, col_types)

        # cleaned sample rows + example values per column
        cleaned, examples = [], {}
        for r in s_rows:
            d = {}
            for c, v in zip(s_cols, r):
                cv = clean_cell(c, v, args.mask, args.max_cell)
                if cv is None or cv == "":
                    continue
                d[c] = cv
                ex = examples.setdefault(c, [])
                s = str(cv)
                if s not in ex and len(ex) < 3:
                    ex.append(s)
            cleaned.append(d)

        rows_txt = "unknown" if est is None else (f"{est:,}" if exact else f"~{est:,} (estimate)")
        out.append(f"## {t}\n")
        meta = [f"**Type:** {'VIEW' if is_view else 'TABLE'}"]
        if engine:
            meta.append(f"**Engine:** {engine}")
        meta.append(f"**Rows:** {rows_txt}")
        if not is_view:
            meta.append(f"**Size:** {human_size((dlen or 0) + (ilen or 0))}")
        out.append(" | ".join(meta) + "\n")
        if comment and comment.upper() != "VIEW":
            out.append(f"_{md_escape(comment)}_\n")

        out.append("| # | Column | Type | Null | Key | Default | Notes | Example values |")
        out.append("|---|--------|------|------|-----|---------|-------|----------------|")
        for n, (cname, ctype, _dt, nullable, ckey, default, extra, ccomment) in enumerate(col_rows, 1):
            notes = " ".join(x for x in (extra, ccomment) if x)
            ex = ", ".join(md_escape(e)[:25] for e in examples.get(cname, []))
            out.append(f"| {n} | `{md_escape(cname)}` | {md_escape(ctype)} | {nullable} | {ckey or ''} | "
                       f"{md_escape(default) if default is not None else ''} | {md_escape(notes)} | {ex} |")
        out.append("")

        if pk_cols:
            out.append(f"**Primary key:** {', '.join(f'`{c}`' for c in pk_cols)}\n")
        idx = idx_by.get(t, {})
        if idx:
            out.append("**Indexes:**\n")
            for name, v in idx.items():
                out.append(f"- `{name}` ({', '.join(v['cols'])}){' UNIQUE' if v['unique'] else ''}")
            out.append("")
        if t in fk_by:
            out.append("**Foreign keys:**\n")
            out.extend(f"- {f}" for f in fk_by[t])
            out.append("")

        # min/max of date columns that start an index (cheap thanks to the index)
        if args.date_ranges and not is_view:
            ranges = []
            for c in col_rows:
                if c[2] in DATE_TYPES and c[0] in lead_cols:
                    try:
                        cur.execute(f"SELECT MIN({q(c[0])}), MAX({q(c[0])}) FROM {q(db)}.{q(t)}")
                        lo, hi = cur.fetchone()
                        ranges.append(f"- `{c[0]}`: {lo} to {hi}")
                    except Exception:
                        pass
            if ranges:
                out.append("**Date ranges (indexed date columns):**\n")
                out.extend(ranges)
                out.append("")

        if is_view:
            try:
                row = fetch(cur, f"SHOW CREATE VIEW {q(db)}.{q(t)}")[0]
                out.append("**View definition:**\n")
                out.append("```sql\n" + str(row[1])[:4000] + "\n```\n")
            except Exception:
                pass

        if err:
            out.append(f"**Sample rows:** could not be read ({md_escape(err)})\n")
        elif not cleaned:
            out.append("**Sample rows:** _table is empty._\n")
        else:
            note = "personal data masked" if args.mask else "NOT masked"
            out.append(f"**Sample rows** ({len(cleaned)} rows, {sample_label}; NULL/empty columns omitted; {note}):\n")
            out.append("```jsonl")
            out.extend(json.dumps(d, ensure_ascii=False, default=str) for d in cleaned)
            out.append("```\n")

    return out, info


# ----------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------
def parse_args():
    p = argparse.ArgumentParser(description="Build a Markdown knowledge base of every MySQL database.")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=3306)
    p.add_argument("--user", required=True)
    p.add_argument("--password", default=None, help="avoid: prefer the prompt or MYSQL_PWD")
    p.add_argument("--ssl", action="store_true", help="encrypt the connection (no certificate check)")
    p.add_argument("--ssl-ca", default=None, help="CA certificate file (implies SSL with verification)")
    p.add_argument("--rows", type=int, default=10, help="sample rows per table (default 10)")
    p.add_argument("--out", default="db_knowledge_base", help="output folder (or file name with --single-file)")
    p.add_argument("--only-db", default="", help="comma separated list of databases to include")
    p.add_argument("--exclude-db", default="", help="comma separated list of databases to skip")
    p.add_argument("--exclude-table", action="append", default=[], help="table name pattern to skip, e.g. 'tmp_*'")
    p.add_argument("--single-file", action="store_true", help="write one .md file only")
    p.add_argument("--exact-counts", action="store_true", help="exact COUNT(*) per table (slow on big tables)")
    p.add_argument("--no-mask", dest="mask", action="store_false", help="do not mask personal data")
    p.add_argument("--no-date-ranges", dest="date_ranges", action="store_false")
    p.add_argument("--timeout", type=int, default=30, help="seconds allowed per query (default 30)")
    p.add_argument("--max-cell", type=int, default=120, help="max characters kept per value (default 120)")
    p.add_argument("--seed", type=int, default=None, help="random seed for repeatable samples")
    a = p.parse_args()
    a.rows = max(1, min(a.rows, 100))
    a.only_db = {x.strip() for x in a.only_db.split(",") if x.strip()}
    a.exclude_db = {x.strip() for x in a.exclude_db.split(",") if x.strip()}
    return a


def connect(a):
    pwd = a.password or os.environ.get("MYSQL_PWD") or getpass.getpass(f"Password for {a.user}@{a.host}: ")
    kw = dict(host=a.host, port=a.port, user=a.user, password=pwd, charset="utf8mb4",
              connect_timeout=15, read_timeout=max(60, a.timeout * 4), autocommit=True)
    if a.ssl_ca:
        kw["ssl_ca"] = a.ssl_ca
    elif a.ssl:
        kw["ssl"] = {"check_hostname": False}
    conn = pymysql.connect(**kw)
    cur = conn.cursor()
    for sql in ("SET SESSION TRANSACTION READ ONLY",
                f"SET SESSION max_execution_time={a.timeout * 1000}",     # MySQL
                f"SET SESSION max_statement_time={a.timeout}"):           # MariaDB
        try:
            cur.execute(sql)
        except Exception:
            pass
    return conn, cur


def build_readme(a, version, db_infos, db_files):
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    L = [f"# Database knowledge base - {a.host}\n",
         f"Generated {now} | Server: {version} | Sample rows per table: {a.rows} | "
         f"Personal-data masking: {'ON' if a.mask else 'OFF'}\n"]
    if not a.mask:
        L.append("> **WARNING:** masking was turned off. This file contains real personal data. Keep it confidential.\n")
    L += [
        "## How to use this for writing queries\n",
        "- Each database has its own section/file with every table: columns, types, keys, indexes, "
        "date ranges and sample rows.",
        "- Row counts marked `~` are estimates from information_schema, not exact.",
        "- Sample rows show real value formats (dates, status text, ids). Empty/NULL columns are omitted from the samples.",
        "- Sample method is stated per table. 'first rows only' means the sample is not random.",
        "- Filter on **indexed** columns (listed per table) and keep date ranges inside the ranges shown.",
        "- Databases often have no foreign keys; see 'Possible join keys' below for shared column names.\n",
        "## Databases\n",
        "| Database | Tables | Views | Est. rows | Details |",
        "|----------|-------:|------:|----------:|---------|",
    ]
    for db, info in db_infos.items():
        nt = sum(1 for t in info["tables"] if t[1] == "TABLE")
        nv = sum(1 for t in info["tables"] if t[1] == "VIEW")
        rows = sum(t[2] or 0 for t in info["tables"])
        L.append(f"| `{db}` | {nt} | {nv} | ~{rows:,} | {db_files[db]} |")
    L.append("\n## All tables\n")
    for db, info in db_infos.items():
        L.append(f"### `{db}`\n")
        if not info["tables"]:
            L.append("_No tables._")
        for t, kind, est in info["tables"]:
            L.append(f"- `{t}`{' (view)' if kind == 'VIEW' else ''}"
                     f"{' - skipped' if kind == 'SKIPPED' else ''}"
                     f"{'' if est is None else f' - ~{est:,} rows'}")
        L.append("")

    shared = {}
    for db, info in db_infos.items():
        for t, cols in info["cols"].items():
            for c, is_key in cols:
                n = norm_name(c)
                if n and n not in GENERIC_NAMES:
                    shared.setdefault(n, {}).setdefault(c, []).append((f"{db}.{t}", is_key))
    hints = []
    for n, variants in shared.items():
        places = [p for v in variants.values() for p in v]
        if len({p[0] for p in places}) >= 2 and any(p[1] for p in places):
            hints.append((len(places), sorted(variants), places))
    hints.sort(key=lambda h: -h[0])
    L.append("## Possible join keys\n")
    L.append("Column names that appear in 2+ tables, at least once as an indexed (leading) column. "
             "`*` marks tables where it is indexed. These are guesses from names only - confirm against the data.\n")
    for _count, names, places in hints[:150]:
        shown = ", ".join(f"`{p[0]}`{'*' if p[1] else ''}" for p in places[:20])
        more = f" ... and {len(places) - 20} more" if len(places) > 20 else ""
        L.append(f"- **{' / '.join(names)}**: {shown}{more}")
    if not hints:
        L.append("_None found._")
    L.append("")
    return L


def main():
    a = parse_args()
    if a.seed is not None:
        random.seed(a.seed)
    try:
        conn, cur = connect(a)
    except pymysql.MySQLError as exc:
        sys.exit(f"Could not connect to {a.host}:{a.port} as {a.user}: {exc}\n"
                 "Check host, port, user and password (use --ssl if the server requires SSL).")
    version = fetch(cur, "SELECT VERSION()")[0][0]
    dbs = [r[0] for r in fetch(cur, "SHOW DATABASES")]
    dbs = [d for d in dbs if d.lower() not in SYSTEM_DBS and d not in a.exclude_db
           and (not a.only_db or d in a.only_db)]
    print(f"Server {version}: documenting {len(dbs)} database(s): {', '.join(dbs)}", file=sys.stderr)

    db_md, db_infos, db_files = {}, {}, {}
    for n, db in enumerate(dbs, 1):
        print(f"[{n}/{len(dbs)}] {db}", file=sys.stderr)
        try:
            db_md[db], db_infos[db] = document_database(cur, db, a)
        except Exception as exc:
            print(f"  ! could not read {db}: {exc}", file=sys.stderr)
            continue
        db_files[db] = "this file" if a.single_file else f"`{re.sub(r'[^A-Za-z0-9_.-]', '_', db)}.md`"
    conn.close()

    readme = build_readme(a, version, db_infos, db_files)
    if a.single_file:
        path = a.out if a.out.lower().endswith(".md") else a.out + ".md"
        parent = os.path.dirname(os.path.abspath(path))
        os.makedirs(parent, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(readme) + "\n---\n\n")
            for db in db_infos:
                f.write("\n".join(db_md[db]) + "\n---\n\n")
        print(f"\nDone: {path}", file=sys.stderr)
    else:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "README.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(readme) + "\n")
        for db in db_infos:
            fname = re.sub(r"[^A-Za-z0-9_.-]", "_", db) + ".md"
            with open(os.path.join(a.out, fname), "w", encoding="utf-8") as f:
                f.write("\n".join(db_md[db]) + "\n")
        print(f"\nDone: {len(db_infos)} database file(s) + README.md in {os.path.abspath(a.out)}", file=sys.stderr)


if __name__ == "__main__":
    main()
