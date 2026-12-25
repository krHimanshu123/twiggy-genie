"""Read-only check of the Git index and unignored working files. Never print matches."""
import re
import subprocess
from pathlib import Path
from dotenv import dotenv_values


def check():
    names = subprocess.check_output(["git","ls-files","-co","--exclude-standard","-z"])
    files = [Path(p.decode()) for p in names.split(b"\0") if p]
    secrets = [v.encode() for k,v in dotenv_values(".env").items()
               if k in {"GEMINI_API_KEY","JWT_SECRET","POSTGRES_PASSWORD","DATABASE_URL"} and v
               and len(v)>15 and not v.startswith("sqlite:")]
    pattern = re.compile(rb"(?:AIza[\w-]{35}|gh[pousr]_[\w]{30,}|-----BEGIN (?:RSA |EC )?PRIVATE KEY-----|postgres(?:ql)?(?:\+psycopg)?://[^\s:/]+:[^\s@/]+@|Bearer [\w=-]{28,}\.[\w=-]{28,})")
    problems = []
    total=0
    for p in files:
        if not p.is_file():
            continue
        total+=p.stat().st_size
        if p.stat().st_size > 10*1024*1024:
            problems.append((str(p),"over 10 MiB"))
            continue
        if set(p.parts) & {".venv","node_modules","__pycache__",".next","artifacts"} or p.suffix in {".db",".sqlite",".pem",".key"} or p.name==".env":
            problems.append((str(p),"private/generated path"))
        raw=p.read_bytes()
        if any(s in raw for s in secrets) or pattern.search(raw):
            problems.append((str(p),"review possible credential"))
    print(len(files),"candidate files,",round(total/1024**2,1),"MiB;",len(problems),"flags")
    for path,issue in problems:
        print(path,issue)
    return bool(problems)


if __name__=="__main__":
    raise SystemExit(check())
