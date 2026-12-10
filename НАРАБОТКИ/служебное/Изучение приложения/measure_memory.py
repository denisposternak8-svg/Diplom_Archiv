from pathlib import Path
import ctypes as c
from ctypes import wintypes as w
import json, threading, time, urllib.request
root=Path(__file__).resolve().parents[3]
model=root/'НАРАБОТКИ/Локальный ИИ'
class Counters(c.Structure):
    _fields_=[('cb',w.DWORD),('PageFaultCount',w.DWORD)]+[(n,c.c_size_t) for n in ['PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage','PrivateUsage']]
kernel=c.WinDLL('kernel32',use_last_error=True)
kernel.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD]; kernel.OpenProcess.restype=w.HANDLE
kernel.CloseHandle.argtypes=[w.HANDLE]
api=c.WinDLL('psapi',use_last_error=True)
api.GetProcessMemoryInfo.argtypes=[w.HANDLE,c.POINTER(Counters),w.DWORD]
pid=int((model/'server.pid').read_text(encoding='utf-8-sig').strip())
handle=kernel.OpenProcess(0x410,False,pid)
if not handle: raise c.WinError(c.get_last_error())
def memory():
    v=Counters(); v.cb=c.sizeof(v)
    if not api.GetProcessMemoryInfo(handle,c.byref(v),v.cb):raise c.WinError(c.get_last_error())
    return {'working_set':v.WorkingSetSize,'peak_working_set_since_start':v.PeakWorkingSetSize,'private_committed':v.PrivateUsage}
payload=json.loads((model/'Результат теста 8B.json').read_text(encoding='utf-8-sig'))['request']
result={}
def query():
    try:
        req=urllib.request.Request('http://127.0.0.1:8087/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=120) as response:result['response']=json.load(response)
    except Exception as exc:result['error']=str(exc)
try:
    before=memory(); start=time.perf_counter(); thread=threading.Thread(target=query); thread.start(); samples=[]
    while thread.is_alive():
        samples.append(memory()); thread.join(.1)
    after=memory(); samples.append(after)
    result.update({'date':'2026-10-27','request':payload,'before':before,'after':after,'sampled_peak_working_set':max(s['working_set'] for s in samples),'sampled_peak_private_committed':max(s['private_committed'] for s in samples),'elapsed_seconds':time.perf_counter()-start,'samples':len(samples),'scope':'llama-server process only; short conductor-heating query; CPU 6 threads, context 4096'})
    (model/'Замер памяти 8B_2026-10-27.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ['request','response']},ensure_ascii=False))
finally:
    kernel.CloseHandle(handle)
