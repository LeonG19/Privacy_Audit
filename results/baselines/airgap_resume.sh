#!/bin/bash
set -eu
for k in $(compgen -e); do case "${k^^}" in *API*KEY*|*TOKEN*) unset "$k";; esac; done
cd "$(dirname "$0")/../.."
unset SERVED_NAME QUANT
export PATH="/mnt/lagarza3/envs/vllm-gemma4-cu128/bin:$PATH"
export PYTHONPATH="$PWD/src" HF_HOME=/mnt/lagarza3/hf_cache
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1 VLLM_USE_FLASHINFER_SAMPLER=0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export XDG_CACHE_HOME=$PWD/results/baselines/cache TMPDIR=$PWD/results/baselines
exec /home/lgarza3/anaconda3/bin/python -u -c '
from ci_audit.baselines import campaign as c
from unittest.mock import patch
import asyncio,sys,time,json
c.freeze()
for p,h in json.loads((c.t.OUT/"freeze.json").read_text()).items():
    assert c.t.sha(c.t.R/p)==h,p
for n in range(3):
    rows=c.core.read(c.path(n))
    assert all(j in rows for j in c.jobs(c.NEW+c.OLD))
    assert all(e["sample"]==n and e["seed"]==c.t.settings(j,n).seed for j,e in rows.items())
    print("AirGapAgent sample",n,"missing",len(set(c.jobs(["airgap"]))-rows.keys()))
original=c.r.attempt
async def only_airgap(s,job,n):
    assert job in c.jobs(["airgap"]) and n in (1,2)
    return await original(s,job,n)
c.r.attempt=only_airgap
c.r.END=float("inf")
sys.argv=["campaign","run"]
with patch.object(c.t.server,"idle",c.shared.capacity),patch.object(c.t.server,"activity",c.shared.residents),patch.object(c.t.server,"ResidentWatch",c.shared.SharedWatch):
    asyncio.run(c.main())
'
