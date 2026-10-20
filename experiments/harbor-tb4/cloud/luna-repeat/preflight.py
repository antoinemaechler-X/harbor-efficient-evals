import json, os, subprocess, urllib.request
from pathlib import Path
base=Path('/opt/harbor-luna-repeat')
secrets=Path('/etc/harbor/openrouter.env').read_text().splitlines()
key=next(x.split('=',1)[1].strip().strip(chr(34)).strip(chr(39)) for x in secrets if x.startswith('OPENROUTER_API_KEY='))
def usage():
 req=urllib.request.Request('https://openrouter.ai/api/v1/key',headers={'Authorization':'Bearer '+key})
 with urllib.request.urlopen(req,timeout=15) as r:return float(json.load(r)['data']['usage'])
start=usage();(base/'preflight-billing.json').write_text(json.dumps({'usage_usd':start}))
home=base/'preflight-home';home.mkdir(exist_ok=True)
(home/'config.toml').write_text('''model_provider = "openrouter"
model_reasoning_effort = "max"
[model_providers.openrouter]
name = "OpenRouter"
base_url = "https://openrouter.ai/api/v1"
env_key = "OPENAI_API_KEY"
wire_api = "responses"
supports_websockets = false
''')
env=dict(os.environ,CODEX_HOME=str(home),OPENAI_API_KEY=key)
work=base/'preflight-work';work.mkdir(exist_ok=True)
exe=str(base/'codex-x86_64-unknown-linux-musl')
common=[exe,'exec','--dangerously-bypass-approvals-and-sandbox','--skip-git-repo-check','--model','gpt-6-luna','--json']
with (base/'preflight-first.jsonl').open('w') as log:
 r=subprocess.run(common+['Run printf "preflight ready\\n" in the shell, then say OK.'],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=150)
assert r.returncode==0,'Initial Codex request failed'
with (base/'preflight-compact.jsonl').open('w') as log:
 r=subprocess.run(common[:2]+['resume','--last']+common[2:]+['-c','model_auto_compact_token_limit=1','Reply only OK.'],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=150)
count=0
for p in home.rglob('rollout*.jsonl'):
 for line in p.read_text().splitlines():
  try:d=json.loads(line)
  except:continue
  if d.get('type')=='compacted':count+=1
result={'first_request_success':True,'compaction_exit_code':r.returncode,'compacted_events':count,'cost_usd':usage()-start}
(base/'preflight-result.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
assert r.returncode==0 and count>0,'Local compaction not verified'
