import sys,pathlib,json,tempfile,threading,types,shutil
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=pathlib.Path.cwd()/'НАРАБОТКИ/Комплект v22 для ПК руководителя'
sys.path.insert(0,str(root/'app'))
import main,external,architecture22 as a
from unified import load_catalog
cards,_=load_catalog()
card=cards['FE00439']
source={'field':'описания','sentences':{'1':'Коэффициент поверхностного натяжения зависит от электрического потенциала; наблюдается электрокапиллярный эффект.'},'paragraphs':{'p':[1]}}
# No model or expert ID sent in the direct prompt.
req=a.request(source,'qwen:test',{'FE00439':card})
pl=json.loads(req['messages'][-1]['content']); assert pl['cards'][0]['n']==1 and 'FE00439' not in req['messages'][-1]['content']
req2=a.request(source,'qwen:test');assert 'cards' not in json.loads(req2['messages'][-1]['content'])
r=a.rag_results([dict(pick=1,sentences=[1],quote='электрокапиллярный эффект')],source,{'FE00439':card})
assert r[0]['proposed_id']=='FE00439'
bad=a.rag_results([dict(pick=1,sentences=[100],quote='нет такого')],{'sentences':{'1':'Это устройство.'},'paragraphs':{'p':[1]}},{'FE00439':card})
assert bad[0]['proposed_id'] is None
idx=a.NameIndex(cards)
d=a.direct_results([dict(effect='Электрокапиллярный эффект',sentences=[1],quote='электрокапиллярный эффект')],source,idx)
assert d[0]['proposed_id']=='FE00439'
assert a.direct_results([dict(effect='Несуществующая карточка блабла',sentences=[1],quote='нет такого')],source,idx)[0]['proposed_id'] is None
class Mock(BaseHTTPRequestHandler):
    def send(self,v):
        b=json.dumps(v).encode();self.send_response(200);self.end_headers();self.wfile.write(b)
    def do_GET(self):
        self.send({'models':[{'name':'qwen:test'}]})
    def do_POST(self):
        req=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        schema=req['format']['properties']['findings']['items']['properties']
        item={'pick':1} if 'pick' in schema else {'effect':'Электрокапиллярный эффект'}
        item.update(sentences=[1],quote='электрокапиллярный эффект')
        self.send({'done':True,'done_reason':'stop','message':{'content':json.dumps({'findings':[item]},ensure_ascii=False)}})
server=ThreadingHTTPServer(('127.0.0.1',0),Mock);threading.Thread(target=server.serve_forever,daemon=True).start();url='http://127.0.0.1:'+str(server.server_port)
class FakeRetriever:
    def __init__(self,*args):pass
    def prepare(self,s,t):return source,{'FE00439':card}
sys.modules['retrieval22']=types.SimpleNamespace(Retriever21=FakeRetriever)
sys.modules['torch']=types.SimpleNamespace(set_num_threads=lambda n:None)
with tempfile.TemporaryDirectory() as tmp:
    external.ROOT=main.ROOT=pathlib.Path(tmp);(main.ROOT/'data').mkdir()
    shutil.copy(root/'data/catalog.json',main.ROOT/'data/catalog.json')
    row={'patent':'2028603','field':'описания','source':source,'full_text':source['sentences']['1'],'expert':[{'name':'Электрокапиллярный эффект','number':'397'}]}
    main.write(main.ROOT/'data/v20.json',[row])
    main.RESULT_ROOT=main.ROOT/'results/test'
    main.TESTS=external.TESTS;main.HTML_PATH=root/'app/index22.html'
    for t in external.TESTS:
        external.worker(t,url,'qwen:test','test')
        r=main.read(main.RESULT_ROOT/t/'2028603.json');assert not r.get('error'),r.get('error')
        assert r['selected_ids']==['FE00439'] and r['results'][0]['proposed_id']=='FE00439'
        s=main.summary(t);assert s['done']==1 and s['matched']==1 and s['raw_matched']==1
        print(t, 'worker & report OK')
server.shutdown();server.server_close()
print('No LLM invoked; simulated local Ollama API.')
