import pathlib
import re
import sys

for log in sorted(pathlib.Path(sys.argv[1]).glob("*.log")):
    text = log.read_text(errors="replace")
    title = re.search(r"verbose title (.*)", text)
    fetches = [(u, int(ms)) for u, ms in re.findall(r"http fetch \w+ \d+ (\S+) (\d+)ms(?! \(cache hit)", text)]
    worst = sorted(fetches, key=lambda f: -f[1])[:2]
    print(log.name[11:23], title[1][:60] if title else "", len(fetches), "fetches", sum(ms for _, ms in fetches), "ms added up; slowest", worst)
