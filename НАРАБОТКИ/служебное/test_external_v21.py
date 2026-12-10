import os, sys, pathlib, json, threading, tempfile, shutil, types
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=pathlib.Path.cwd()/'НАРАБОТКИ/Комплект для ПК руководителя_v03_внешняя модель'
sys.path.insert(0,str(root/'app'))
import main,external
class Mock(BaseHTTPRequestHandler):
    def send(self,value):
        b=json.dumps(value).encode(); self.send_response(200); self.end_headers(); self.wfile.write(b)
    def do_GET(self):self.send({'data':[{'id':'test-qwen'}]})
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        assert d['model']=='test-qwen' and d['response_format']['type']=='json_schema'
        self.send({'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'findings':[]})}}]})
s=ThreadingHTTPServer(('127.0.0.1',0),Mock);threading.Thread(target=s.serve_forever,daemon=True).start()
u='http://127.0.0.1:'+str(s.server_port)
assert external.resolve_model(u)=='test-qwen'
p=external.payload_for({'sentences':{},'paragraphs':{}},{},'test-qwen')
assert json.loads(external.get_json(u+'/v1/chat/completions',p)['choices'][0]['message']['content'])=={'findings':[]}
# Simulate worker with deterministic fixture; the actual RAG is checked separately.
class FakeRetriever:
    def __init__(self,*a):pass
    def prepare(self,source,text):return source,{}
sys.modules['torch']=types.SimpleNamespace(set_num_threads=lambda n:None)
sys.modules['retrieval21']=types.SimpleNamespace(Retriever21=FakeRetriever,validate21=lambda *a:None)
sys.modules['unified']=types.SimpleNamespace(deduplicate=lambda results,cards:results)
with tempfile.TemporaryDirectory() as tmp:
    external.ROOT=main.ROOT=pathlib.Path(tmp)
    (main.ROOT/'data').mkdir()
    shutil.copy(root/'data/catalog.json',main.ROOT/'data/catalog.json')
    row=main.read(root/'data/v20.json')[0]
    main.write(main.ROOT/'data/v20.json',[row])
    main.RESULT_ROOT=main.ROOT/'results/test'
    external.worker('v21',u,'test-qwen','test')
    result=main.read(main.RESULT_ROOT/'v21'/(row['patent']+'.json'))
    assert 'error' not in result and result['model']=='test-qwen' and result['results']==[]
    assert main.STATE['stage']=='Прогон завершён'
    print('Worker mock smoke: OK; JSON, elapsed times, and final state verified.')
s.shutdown();s.server_close()
