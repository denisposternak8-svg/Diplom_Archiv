import sys, pathlib, json, threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=pathlib.Path.cwd()/'НАРАБОТКИ/Комплект v21 Lite для ПК руководителя'
sys.path.insert(0,str(root/'app'))
import external,bootstrap,main
class Mock(BaseHTTPRequestHandler):
    def send(self,value):
        b=json.dumps(value).encode(); self.send_response(200); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path=='/api/tags':self.send({'models':[{'name':'qwen:test'}]})
        else:self.send({'data':[{'id':'qwen:test'}]})
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        assert self.path=='/api/chat' and d['model']=='qwen:test' and d['format']['type']=='object' and d['stream']==False and d['think']==False
        self.send({'done':True,'done_reason':'stop','message':{'content':json.dumps({'findings':[]})}})
server=ThreadingHTTPServer(('127.0.0.1',0),Mock);threading.Thread(target=server.serve_forever,daemon=True).start()
u='http://127.0.0.1:'+str(server.server_port)
assert external.discover_server({'api':u})==(u,'qwen:test')
assert external.backend_for(u)=='ollama'
p=external.payload_for({'sentences':{},'paragraphs':{}},{},'qwen:test')
raw,choice,sent=external.model_completion(u,'ollama',p)
assert json.loads(choice['message']['content'])=={'findings':[]}
assert choice['finish_reason']=='stop'
assert len(main.read(main.plan_path('v21')))==69 and len(main.read(main.plan_path('v21.1')))==30
assert not bootstrap.valid_weights()
server.shutdown();server.server_close()
print('Ollama detection and native schema request: OK; plans: 69 / 30; bootstrap detects missing weights.')
