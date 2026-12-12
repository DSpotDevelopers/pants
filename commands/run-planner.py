import hashlib, json, os, pathlib, subprocess, sys, time
root = pathlib.Path(__file__).parent
runtime = root / "candidate-runtime"
folder = root / sys.argv[1]
folder.mkdir(exist_ok=True)
env = {**os.environ, "PATH": str(runtime / "bin") + os.pathsep + os.environ["PATH"],
       "NO_SCIE_WARNING": "1", "PANTS_PANTSD": "true", "PANTS_WATCH_FILESYSTEM": "true",
       "PANTS_SUBPROCESSDIR": str(folder / "pids"), "PANTS_RULE_THREADS_CORE": "2",
       "PANTS_PROCESS_EXECUTION_LOCAL_PARALLELISM": "1", "RUNNER_TEMP": str(folder),
       "GITHUB_OUTPUT": str(folder / "outputs")}
module = runtime / "lib/python3.14/site-packages/pants/backend/javascript/package_json.py"
start = time.monotonic()
with (folder / "step.log").open("w") as log:
    done = subprocess.run(["bash", "-e", str(root / "planner-step.sh")], env=env,
                          stdout=log, stderr=subprocess.STDOUT)
answer = {"label": sys.argv[1], "seconds": time.monotonic() - start, "exit": done.returncode,
          "module_sha256": hashlib.sha256(module.read_bytes()).hexdigest()}
for p in (folder / "pids").glob("*/pantsd/pid"):
    pid = int(p.read_text())
    status = pathlib.Path("/proc", str(pid), "status")
    if status.exists():
        answer["daemon"] = {"pid": pid, "memory": [line for line in status.read_text().splitlines()
            if line.startswith(("VmHWM", "VmRSS"))]}
(folder / "timing.json").write_text(json.dumps(answer, indent=2) + "\n")
print(json.dumps(answer), flush=True)
sys.exit(done.returncode)
