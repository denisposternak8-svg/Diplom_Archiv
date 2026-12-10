import concurrent.futures as cf
import collections,datetime,hashlib,html,json,re,threading,time
from pathlib import Path
import requests

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'НАРАБОТКИ/Источники/Научная обоснованность К6_v01'
CACHE=OUT/'Служебные ответы поиска'; CACHE.mkdir(parents=True,exist_ok=True)
CARDS=json.loads((ROOT/'НАРАБОТКИ/Локальный ИИ/Тест Bonsai 2/cards.json').read_text(encoding='utf-8-sig'))
SESSION=requests.Session()
SESSION.headers['User-Agent']='DiplomaLiteratureCollector/1.0 (academic bibliography)'
LAST_REQUEST=0.0
# Проверяемые поисковые эквиваленты; это запросы, не утверждения о тождестве источников.
EN={1:'skin effect',2:'spark discharge',3:'radiation pressure',4:'Cotton Mouton effect',5:'triboelectric effect',6:'electret electric field',7:'Newton law gravitation',8:'Hall effect',9:'dielectric heating',10:'thermal ionization',11:'electrostatic induction',12:'adsorption',13:'induction heating',14:'electromagnetic induction',15:'glow discharge',16:'magnetostriction',17:'hydrostatic pressure',18:'arc discharge',19:'thermal expansion solids',20:'secondary electron emission',21:'pyroelectric effect',22:'X ray ionization gas',23:'Hooke law',24:'pressure dependence boiling temperature',25:'heat transfer heating',26:'direct piezoelectric effect',27:'Rayleigh scattering',28:'Curie law',29:'thermal expansion liquids gases',30:'thermal demagnetization',31:'gas ionization electric field',32:'self inductance',33:'parallel plate capacitor area capacitance',34:'alternating field demagnetization',35:'superconducting heat capacity',36:'Stokes law drag',37:'Ohm law',38:'critical current superconductivity',39:'critical magnetic field superconductivity',41:'displacement current magnetic field',42:'magnetic field electric current',43:'Bloch law magnetization',44:'Penning discharge',45:'pressure melting temperature',46:'corona discharge',48:'dielectric hysteresis',49:'Curie Weiss law',50:'Faraday effect',51:'light absorption',52:'bremsstrahlung',53:'thermal conduction isotropic solids',54:'polytropic process temperature volume',55:'isochoric pressure temperature',56:'isobaric volume temperature',57:'isothermal pressure volume',58:'adiabatic pressure temperature',59:'adiabatic temperature volume',60:'polytropic pressure temperature',61:'polytropic pressure volume',62:'adiabatic pressure volume',65:'superconductivity',66:'Joule heating',67:'Coulomb law',68:'thermionic emission',69:'infrared heating',70:'Cherenkov radiation',71:'sound absorption',72:'magnetic torque current loop',73:'Meissner effect',74:'sliding friction velocity',77:'permanent magnet magnetic field',78:'acoustic Doppler effect',79:'optical Doppler effect',80:'Kerr effect',81:'photoelectric effect',82:'capacitor capacitance plate separation',83:'Archimedes principle buoyancy',84:'eddy currents',85:'magnetic hysteresis',87:'magnetization',88:'Newton second law',89:'magnetoresistance',90:'thermal radiation',91:'dielectric polarization',92:'Ampere force law',93:'birefringence',94:'linear dichroism',95:'semiconductor thermoresistance',96:'photoconductivity',97:'metal temperature resistivity',98:'barometric formula',99:'electrocaloric effect',100:'particle light scattering',101:'dynamic light scattering',102:'vibratory transport',103:'total internal reflection',104:'optical activity',105:'Brewster law',107:'Wien displacement law',108:'sliding friction normal force',109:'rolling friction normal force',110:'adiabatic demagnetization cooling',111:'isothermal demagnetization entropy',114:'accelerating charge radiation',115:'characteristic X ray radiation',117:'Fick first law diffusion',118:'Fick second law diffusion',123:'mutual inductance',124:'Debye heat capacity',125:'Dulong Petit law',126:'photoionization',127:'centrifugal force',128:'Coriolis force',129:'magnetic skin effect',130:'glow discharge emission',131:'superconductivity isotope effect',134:'Mossbauer effect',136:'convective heat transfer',137:'electron positron annihilation',139:'adhesion',141:'electrolyte electrical conductivity',142:'acoustic holography',143:'impact ionization',144:'anomalous sound absorption',145:'aerodynamic heating',146:'aerodynamic force',148:'ultrasound generation',149:'bulk viscosity',150:'atom molecule diffraction',151:'holography',152:'combustion',153:'electrical double layer',155:'thermoelasticity',157:'X ray diffraction',158:'electron diffraction',159:'Joule Thomson throttling',160:'paramagnetism',161:'diamagnetism',164:'antiferromagnetism',165:'ferrimagnetism',166:'ferromagnetism',167:'surface tension',169:'impact mechanics',170:'shock waves solids',171:'physical pendulum',176:'electrolysis',177:'Wiedemann Franz law',179:'Bernoulli equation',180:'frequency dependent bulk viscosity',181:'magnetic pressure',184:'neutron diffraction',186:'polarized light interference',187:'cohesion',189:'sound refraction',190:'torsion pendulum',191:'frictional heating',192:'deformation heating',193:'Brillouin scattering',195:'sound reflection',196:'specular reflection',197:'hydrodynamic cavitation',198:'lever principle',199:'acoustic cavitation',200:'spring pendulum',201:'thrust reaction force',202:'resonance',203:'pressure force',204:'compressed gas force',205:'Joule Thomson effect',206:'optical dispersion',208:'elastic deformation Hooke law',209:'avalanche breakdown',210:'Torricelli law',211:'magnetic viscosity',212:'magnetoplastic effect',215:'corona electret polarization',217:'Nernst effect',218:'ultrasonic surface strengthening',224:'acoustoelectric effect',227:'ultrasonic plastic deformation',229:'photorefractive effect',230:'Josephson effect',231:'photoadsorption',232:'Kondo effect',238:'galvanomagnetic effect',239:'Einstein de Haas effect',240:'photovoltaic effect',241:'magnetocaloric effect',242:'acousto optic refraction',243:'Magnus effect',244:'inverse piezoelectric effect',245:'bolometric effect',248:'Gunn effect',250:'electroosmosis',251:'Barkhausen effect',252:'Barnett effect',253:'AC Josephson effect',254:'Sadovsky effect',256:'sputtering',258:'electrostriction',263:'triboluminescence',265:'thermodiffusion',269:'acousto electron emission',272:'sonoluminescence',273:'Ettingshausen effect',275:'Poiseuille law',277:'electroluminescence',284:'pressure dependence liquid viscosity',285:'temperature dependence gas viscosity',286:'temperature dependence liquid viscosity',287:'piezomagnetic effect',288:'Thomson thermoelectric effect',289:'cryoluminescence',290:'strain hardening',291:'superplasticity',292:'photoelasticity',294:'Villari effect',295:'explosive electron emission',296:'superparamagnetism',297:'Peltier effect',299:'piezoresistive effect',301:'photoluminescence',305:'field electron emission',307:'Seebeck effect',309:'acoustic radiation pressure',319:'Pockels effect',321:'magnetohydrodynamic dynamo',327:'adsorption luminescence',355:'third harmonic generation',360:'unipolar induction',365:'quadratic electrocaloric effect',378:'ultrasonic degassing',379:'thermal defocusing',380:'photocatalysis',422:'metal quenching',423:'betatron radiation',424:'van t Hoff equation',429:'water hammer',433:'boiling point elevation',435:'Henry law',440:'Senftleben effect',444:'second Wien effect',445:'first Wien effect',447:'radiometric force',455:'laser metal evaporation',456:'exoelectron emission',457:'capillary flow',459:'thermocapillary flow',487:'quantum Hall effect',489:'Dufour effect'}

def writejson(path,obj):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8');tmp.replace(path)

STOP=set('effect effects law the a an of and in on by for to with from dependence physical properties temperature field electric magnetic thermal влияние зависимость эффект эффекта закон при от на в и по для с'.split())
def tokens(s):
    return {w[:7] for w in re.findall(r'[a-zа-яё]+',s.lower()) if len(w)>2 and w not in STOP}

def clean(s):return re.sub('<[^>]+>',' ',s or '').strip()

def one(card,force=False):
    global LAST_REQUEST
    fid=card['IDFE'];query=EN.get(int(fid),card['name']);path=CACHE/f'{fid}.json'
    if path.exists() and not force:return json.loads(path.read_text(encoding='utf-8'))
    result={'IDFE':fid,'name':card['name'],'query':query,'query_language':'en' if int(fid) in EN else 'ru','searched_at':'2026-12-01','status':'pending','candidates':[]}
    params={'query.title':query,'rows':5,'filter':'type:journal-article','select':'DOI,title,author,published,container-title,URL,link,abstract,license'}
    for attempt in range(3):
        try:
            time.sleep(max(0,1.05-(time.monotonic()-LAST_REQUEST)))
            LAST_REQUEST=time.monotonic()
            r=SESSION.get('https://api.crossref.org/works',params=params,timeout=(8,24))
            if r.status_code==429:time.sleep(8*(attempt+1));continue
            r.raise_for_status();items=r.json()['message']['items']
            for x in items:
                title='; '.join(x.get('title',[]));qt=tokens(query);tt=tokens(title);overlap=sorted(qt&tt)
                ratio=len(qt&tt)/max(1,len(qt));hint=ratio>=.6 and len(qt&tt)>=min(2,len(qt)) and bool(qt)
                result['candidates'].append({'doi':x.get('DOI'),'title':title,'authors':[(' '.join([a.get('given',''),a.get('family','')])).strip() for a in x.get('author',[])],'journal':'; '.join(x.get('container-title',[])),'published':x.get('published',{}).get('date-parts',[]),'url':x.get('URL'),'crossref_pdf_links':[y for y in x.get('link',[]) if y.get('content-type')=='application/pdf'],'licenses':x.get('license',[]),'abstract_available':bool(x.get('abstract')),'title_overlap':overlap,'title_overlap_ratio':round(ratio,3),'lexical_hint':hint,'relation_status':'unreviewed','evidence_type':'not_assessed','metadata_provider':'Crossref'})
            result['status']='searched';break
        except Exception as e:
            result['error']=str(e)[:240]
            if attempt<2:time.sleep(2+attempt)
    if result['status']!='searched':result['status']='search_error'
    writejson(path,result);return result

def rebuild(records):
    byid={x['IDFE']:x for x in records};entries=[]
    for c in CARDS:
        r=byid.get(c['IDFE'],{'status':'not_searched','candidates':[]})
        folder=OUT/'Эффекты'/('IDFE_'+c['IDFE'].zfill(4));folder.mkdir(parents=True,exist_ok=True)
        record={**c,**r,'verified_sources':[]};writejson(folder/'Источники.json',record);entries.append(record)
    writejson(OUT/'Реестр_всех_эффектов.json',entries)
    return entries

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True);results=[];start=time.time()
    with cf.ThreadPoolExecutor(max_workers=1) as pool:
        futures=[pool.submit(one,c) for c in CARDS]
        for f in cf.as_completed(futures):
            results.append(f.result())
            if len(results)%25==0:
                print(json.dumps({'done':len(results),'total':len(CARDS),'ok':sum(x['status']=='searched' for x in results),'seconds':round(time.time()-start)},ensure_ascii=False),flush=True)
            if len(results)%100==0:rebuild(results)
    entries=rebuild(results)
    stats={'total_effects':len(entries),'searched':sum(x['status']=='searched' for x in entries),'search_errors':sum(x['status']=='search_error' for x in entries),'candidate_links':sum(len(x['candidates']) for x in entries),'unique_dois':len({s['doi'] for x in entries for s in x['candidates']}),'effects_with_lexical_hint':sum(any(s['lexical_hint'] for s in x['candidates']) for x in entries),'seconds':round(time.time()-start)}
    writejson(OUT/'Итоги_поиска.json',stats);print(json.dumps(stats),flush=True)
