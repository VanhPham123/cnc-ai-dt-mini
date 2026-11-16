"""Run: python scripts/check_environment.py; reads basic environment, changes nothing."""
import sys,platform,os,shutil,json,importlib.util
print(json.dumps({"python":sys.version,"executable":sys.executable,"platform":platform.platform(),"cpu_count":os.cpu_count(),"disk_free_GB":round(shutil.disk_usage('.').free/1e9,2),"installed":{m:bool(importlib.util.find_spec(m)) for m in ['numpy','pandas','sklearn','torch','streamlit']}},indent=2))
