"""Build a simulation-only Cyberwave code controller with the frozen league rules."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REV = "dd5333702ea5999851c3b3d75033201b0dd10c1e"


def source(start, stop):
    if not 160 <= start < stop <= 960:
        raise ValueError("outside the replication plan")
    scene = ROOT / "scene"
    assets = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((scene / "assets").iterdir())
        if p.is_file() and not p.name.startswith(".")
    }
    xml = (scene / "duel.xml").read_text()
    ref = json.loads((scene / "rink_180356.json").read_text())
    core = (
        (ROOT / "league.py")
        .read_text()
        .split("assert M.opt.timestep")[1]
        .split("def main():")[0]
    )
    return (
        (ROOT / "players.py").read_text()
        + f"""
import random
import itertools
import mujoco as mj
import time
import io
import zipfile
import hashlib
import urllib.request
import json
import threading
START_ID={start}
STOP_ID={stop}
REV={REV!r}
REF={ref!r}
ASSETS={assets!r}
XML={xml!r}
ARC=Arc(REF['q'],1,*REF['limits'])
def load_model():
    url='https://codeload.github.com/balakhonoff/so101-hockey-league/zip/'+REV
    with urllib.request.urlopen(url,timeout=45) as stream:
        archive=zipfile.ZipFile(io.BytesIO(stream.read()))
    bundle={{}}
    for name,digest in ASSETS.items():
        payload=archive.read('so101-hockey-league-'+REV+'/scene/assets/'+name)
        if hashlib.sha256(payload).hexdigest()!=digest:raise ValueError('Scene asset mismatch')
        bundle[name]=payload
    return mj.MjModel.from_xml_string(XML,assets=bundle)

def initialize():
    global M,BATS,OFFSET,START
    M=load_model()
    assert M.opt.timestep"""
        + core.split("def serve")[0].replace("\n", "\n    ")
        + "\n\ndef serve"
        + core.split("def serve")[1]
        + """
def benchmark():
    try:
        print("LEAGUE_VERSION",mj.__version__,np.__version__,START_ID,STOP_ID,flush=True)
        initialize()
        print("LEAGUE_READY",M.nq,M.nu,M.nmesh,flush=True)
        t=time.monotonic()
        for i in range(START_ID,STOP_ID):
            entries=[]
            for a,b in itertools.combinations(PLAYERS,2):
                for l,r in [(a,b),(b,a)]:
                    v=play((i,l,r))
                    entries.append("%d:%d:%d:%s"%v[3:])
            print("LEAGUE_ROW",i,",".join(entries),round(time.monotonic()-t,2),flush=True)
        print("LEAGUE_DONE",START_ID,STOP_ID,flush=True)
    except Exception as e:
        print("LEAGUE_ERROR",type(e).__name__,str(e)[:240],flush=True)

def control(sim,sim_time,artifacts=None):
    if not getattr(control,"started",False):
        control.started=True
        threading.Thread(target=benchmark,daemon=True).start()
"""
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--start", type=int, default=160)
    p.add_argument("--stop", type=int, default=960)
    args = p.parse_args()
    code = source(args.start, args.stop)
    compile(code, "controller", "exec")
    args.output.write_text(code)
