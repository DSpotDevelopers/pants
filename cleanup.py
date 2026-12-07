"""Remove this unit's regenerable outputs only after process and Git checks."""
import json, os, shutil, stat, subprocess
from pathlib import Path
job=Path('/jobs/codex-b-r1-20261008')
repo=Path('/home/adrian/worktrees/pants')
paths=[job/'cache-disk/xdg-cache/nce',job/'cache-disk/xdg-cache/pants/lmdb_store',job/'cache-disk/xdg-cache/pants/named_caches/pex_root',Path('/home/adrian/.cache/pex')]
paths += [repo/'src/python/pants'/rel for rel in ['bin/native_client','bin/sandboxer','bin/pants_lock','engine/internals/native_engine.so','engine/internals/native_engine.so.metadata']]
paths += list((job/'cache-disk/tmp').glob('immutable_inputs*'))
paths=[p for p in paths if p.exists()]
references=[]
def holds(value,p):
 return value==str(p) or value.startswith(str(p)+'/')
for proc in Path('/proc').iterdir():
 if not proc.name.isdigit():continue
 try:
  if proc.stat().st_uid!=os.getuid():continue
  state=next(line for line in (proc/'status').read_text().splitlines() if line.startswith('State:')).split()[1]
  if state=='Z':continue  # Exited zombies have no open files, cwd or mappings.
  refs=[]
  for name in ['cwd','exe']:
   try:refs.append(os.readlink(proc/name))
   except FileNotFoundError:pass
  try:
   for fd in (proc/'fd').iterdir():
    try:refs.append(os.readlink(fd))
    except FileNotFoundError:pass
   refs += [s.split(maxsplit=5)[5] for s in (proc/'maps').read_text().splitlines() if len(s.split(maxsplit=5))==6]
  except FileNotFoundError:pass
  for p in paths:
   if any(holds(v.removesuffix(' (deleted)'),p) for v in refs):references.append({'path':str(p),'pid':proc.name})
 except FileNotFoundError:pass
 except PermissionError as error:raise SystemExit('Process ownership proof unavailable: '+str(proc)) from error
if references:raise SystemExit(json.dumps({'held':references}))
result=[]
for p in paths:
 if p.is_symlink() or (p/'.keep').exists():raise SystemExit('Protected candidate: '+str(p))
 for repo in [repo]:
  if p.is_relative_to(repo):
   relative=str(p.relative_to(repo))
   if subprocess.check_output(['git','ls-files','--',relative],cwd=repo):raise SystemExit('Tracked candidate: '+str(p))
   if subprocess.run(['git','check-ignore','-q',relative],cwd=repo).returncode:raise SystemExit('Not ignored: '+str(p))
 result.append({'removed':str(p),'proof':'owned regenerable ignored dependencies/export or execution cache; no process cwd, fd, executable or mapping; no top-level retention marker; all checks ended'})
 # Tool-created read-only directories need owner write access to unlink their entries.
 # Directory mode changes cannot propagate through the cached files' hard links.
 if p.is_file():
  p.unlink()
  continue
 for base,dirs,files in os.walk(p,followlinks=False):
  directory=Path(base);info=directory.stat()
  if info.st_uid!=os.getuid():raise SystemExit('Not owned: '+str(directory))
  if not info.st_mode&stat.S_IWUSR:directory.chmod(stat.S_IMODE(info.st_mode)|stat.S_IWUSR)
 shutil.rmtree(p)
 (job/'outbox/pants-extraction-8565/cleanup.json').write_text(json.dumps(result,indent=2)+'\n')
(job/'outbox/pants-extraction-8565/cleanup.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
