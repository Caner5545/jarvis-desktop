import os,json,datetime,webbrowser,getpass,secrets,subprocess,sqlite3
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.request import Request,urlopen
from urllib.error import HTTPError
APPS={"calculator":"calc.exe","editor":"notepad.exe","paint":"mspaint.exe"}
# Lokale Daten liegen außerhalb des Quellcodes.
base_dir = Path(os.environ.get("JARVIS_HOME") or Path(os.environ["LOCALAPPDATA"]) / "JarvisDesktop").expanduser().resolve()
base_dir.mkdir(parents=True, exist_ok=True)
NOTES = base_dir / "Notizen.txt"
DEFAULT_CITY = os.environ.get("JARVIS_CITY", "Berlin").strip() or "Berlin"
history=[]
import io, wave, re, functools, time, threading
from urllib.request import build_opener, ProxyHandler
local=build_opener(ProxyHandler({}))
def request(path,data=None,timeout=180):
    req=Request("http://127.0.0.1:11434/api/"+path,None if data is None else json.dumps(data).encode(),{"Content-Type":"application/json"})
    with local.open(req,timeout=timeout) as r:return json.load(r)
def setup():
    import shutil
    ollama=shutil.which("ollama") or str(Path(os.environ["LOCALAPPDATA"])/"Programs/Ollama/ollama.exe")
    try:request("tags",timeout=3)
    except OSError:
        subprocess.Popen([ollama,"serve"])
        for _ in range(40):
            time.sleep(1)
            try:request("tags",timeout=2);break
            except OSError:pass
        else:raise RuntimeError("Ollama startet nicht")
    if not request("tags")["models"]:
        print("Kein Ollama-Modell installiert. Bitte vorhandenes Modell prüfen.")
    print("Lade Whisper und Stimmen ...")
    from huggingface_hub import snapshot_download
    if not Path("whisper/model.bin").exists():
        snapshot_download("Systran/faster-whisper-small",local_dir="whisper",allow_patterns=["*.json","*.txt","model.bin"])
    recognizer("small")
    load_voices()
    Path("ready").touch()
def load_voices():
    import shutil
    for lang,name in voices.items():
        try:
            loc,person,quality=name.split("-")
            base=f"https://huggingface.co/rhasspy/piper-voices/resolve/main/{loc[:2]}/{loc}/{person}/{quality}/{name}.onnx"
            for ext in ["",".json"]:
                target=Path(name+".onnx"+ext)
                if target.is_file() and target.stat().st_size>0:continue
                print("Lade",target)
                tmp=Path(str(target)+".part")
                with urlopen(base+ext,timeout=60) as r,tmp.open("wb") as f:
                    shutil.copyfileobj(r,f)
                    if r.headers.get("Content-Length") and f.tell()!=int(r.headers["Content-Length"]):raise IOError("Download unvollstaendig")
                if ext:json.loads(tmp.read_bytes())
                elif tmp.stat().st_size<1000000:raise IOError("Modelldatei zu klein")
                os.replace(tmp,target)
            say("Test",lang)
            print(name,"OK")
        except Exception as e:
            print(name,"nur Text, erneuter Versuch beim naechsten Start:",e)
voices={"de":"de_DE-thorsten-medium","tr":"tr_TR-dfki-medium"}
import gc

medium_dir=base_dir/"whisper-medium"
speech_file=base_dir/"sprache.json"
model_lock=threading.RLock()
request_lock=threading.Lock()
def read_speech():
    try:return json.loads(speech_file.read_text(encoding="utf8"))
    except Exception:return {}
def save_speech(**changes):
    with request_lock:
        cfg=read_speech()
        cfg.update(changes)
        tmp=speech_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(cfg),encoding="utf8")
        tmp.replace(speech_file)
model_dirs={"small":base_dir/"whisper","medium":medium_dir,"turbo":base_dir/"whisper-large-v3-turbo"}
model_repos={"medium":"Systran/faster-whisper-medium","turbo":"mobiuslabsgmbh/faster-whisper-large-v3-turbo"}

def installed(name):
    folder=model_dirs[name]
    required=["config.json","tokenizer.json","model.bin"]
    if name=="turbo":required.append("preprocessor_config.json")
    try:
        return (all((folder/f).is_file() for f in required)
                and any((folder/f).is_file() for f in ("vocabulary.txt","vocabulary.json"))
                and (folder/"model.bin").stat().st_size>100_000_000)
    except OSError:
        return False

def preferred_model():
    mode=read_speech().get("mode13","auto")
    return mode if mode in model_dirs and installed(mode) else "auto"

active_model="auto"
model_status="Bereit"
switching=False
def model_info():
    cfg=read_speech()
    return dict(model=active_model,status=model_status,ready=installed("medium"),turboReady=installed("turbo"),loading=switching,mic=cfg.get("mic",""),fast=cfg.get("fast",False),language=cfg.get("language13","auto"))
def change_model(name):
    global active_model,model_status,switching
    try:
        if name in model_repos and not installed(name):
            model_status=name.title()+" wird heruntergeladen …"
            from huggingface_hub import snapshot_download
            snapshot_download(model_repos[name],local_dir=str(model_dirs[name]),
                              allow_patterns=["model.bin","*.json","vocabulary.txt"],max_workers=2)
            if not installed(name):raise ValueError("unvollständig")
        model_status="Modell wird gestartet …"
        with model_lock:
            try:recognizer("small" if name=="auto" else name)
            except Exception:
                recognizer("small")
                active_model="small"
                raise
            active_model=name
            save_speech(model=name,mode13=name)
            model_status="Bereit"
    except Exception as e:
        print("Modell:",e)
        model_status="Wechsel fehlgeschlagen · "+active_model.title()+" aktiv. Internet und Speicher prüfen."
    finally:switching=False
def switch(name):
    global switching,model_status
    if name not in ("auto","small","medium","turbo"):raise ValueError
    with request_lock:
        if switching:return
        switching=True
        model_status="Startet …"
        threading.Thread(target=change_model,args=(name,),daemon=True).start()
def model_order(seconds,compare):
    extras=[m for m in ("turbo","medium") if installed(m)]
    if active_model=="auto":
        order=extras+["small"] if seconds>=6 else ["small"]+extras
    else:
        order=[active_model]+[m for m in ["small"]+extras if m!=active_model]
    return order if compare else order[:2 if active_model=="auto" else 1]

def timed_speech(raw,pcm,lang,compare=False):
    samples=decode_samples(raw,pcm)
    audible=samples.size>=1600 and np.max(np.abs(samples))>=.003
    with model_lock:
        results=[]
        for name in model_order(samples.size/16000,compare):
            start=time.perf_counter()
            quality={}
            try:
                text,language=transcribe(samples,True,lang,name,quality)
            except Exception as exc:
                print("Spracherkennung",name,exc,flush=True)
                text,language="",""
                quality=dict(uncertain=True,notice="Modell konnte die Aufnahme nicht verarbeiten.")
            results.append(dict(model=name,text=text,lang=language,**quality,
                                seconds=round(time.perf_counter()-start,2)))
            if not audible or (not compare and not quality["uncertain"]):break
        best=next((r for r in results if not r["uncertain"]),results[0])
        return dict(best,results=results)

# Vor dem Laden eines anderen Modells den belegten Speicher freigeben.
_loaded_name=None
def recognizer(name="small"):
    global _loaded_name
    if name!=_loaded_name:
        _load_model.cache_clear()
        gc.collect()
        _loaded_name=name
    return _load_model(name)

@functools.lru_cache(1)
def _load_model(name):
    from faster_whisper import WhisperModel
    class Bilingual(WhisperModel):
        def detect_language(self,*args,**kwargs):
            _,_,probs=super().detect_language(*args,**kwargs)
            pair=sorted(((l,p) for l,p in probs if l in {"tr","de"}),key=lambda z:-z[1])
            return pair[0][0],pair[0][1],pair
    return Bilingual(str(model_dirs[name]),device="cpu",compute_type="int8",cpu_threads=max(2,min(6,(os.cpu_count() or 4)//2)),local_files_only=True)
import numpy as np
profile=base_dir/"jarvis-muster.npz"
def features(raw):
    x=np.frombuffer(raw,dtype="<i2").astype(float)/32768
    if not 3600<=len(x)<=48000:return None
    frames=np.lib.stride_tricks.sliding_window_view(x,400)[::240]
    rms=np.sqrt(np.mean(frames**2,axis=1))
    use=np.flatnonzero(rms>max(.003,rms.max()*.08))
    if len(use)<10:return None
    frames=frames[max(0,use[0]-2):use[-1]+3]
    if not 14<=len(frames)<=120:return None
    power=abs(np.fft.rfft((frames[:,1:]-.97*frames[:,:-1])*np.hanning(399),512))**2
    hz=np.arange(257)*31.25
    bins=np.geomspace(780,8200,28)-700
    bank=np.array([np.maximum(0,np.minimum((hz-a)/(b-a),(c-hz)/(c-b))) for a,b,c in zip(bins,bins[1:],bins[2:])])
    mel=np.log(power@bank.T+1e-7)
    cep=mel@np.cos(np.pi*(np.arange(26)[:,None]+.5)*np.arange(1,14)/26)
    cep-=cep.mean(axis=0)
    return cep/(np.linalg.norm(cep,axis=1,keepdims=True)+1e-6)
def distance(x,y):
    if max(len(x),len(y))>1.85*min(len(x),len(y)):return 1.
    costs=1-x@y.T
    z=np.full((len(x)+1,len(y)+1),np.inf);z[0,0]=0
    for i,row in enumerate(costs,1):
        for k,v in enumerate(row,1):
            z[i,k]=min(z[i-1,k-1]+2*v,z[i,k-1]+v+.13,z[i-1,k]+v+.13)
    return float(z[-1,-1]/(len(x)+len(y)))
def matches(x,refs):
    if x is None:return False
    scores=sorted(distance(x,r) for r in refs)
    return scores[0]<.39 and scores[1]<.50
refs=[];training=[]
if profile.exists():
    try:
        with np.load(profile,allow_pickle=False) as archive:refs=[archive[str(i)] for i in range(3)]
    except Exception:refs=[]
def learn(raw,first):
    global refs
    if first:training.clear()
    x=features(raw)
    if x is None or (training and min(distance(x,r) for r in training)>.58):return {"retry":True}
    training.append(x)
    if len(training)==3:
        np.savez(profile,**{str(i):r for i,r in enumerate(training)})
        refs=training.copy();training.clear()
    return {"ok":True}

def decode_samples(audio,raw):
    if raw:
        samples=np.frombuffer(audio,dtype="<i2").astype(np.float32)/32768
    else:
        import av
        with av.open(io.BytesIO(audio),mode="r") as f:
            conv=av.AudioResampler(format="flt",layout="mono",rate=16000)
            chunks=[out.to_ndarray().reshape(-1) for frame in f.decode(audio=0) for out in conv.resample(frame)]
            chunks.extend(out.to_ndarray().reshape(-1) for out in conv.resample(None))
        if not chunks:return np.empty(0,dtype=np.float32)
        samples=np.concatenate(chunks)
    return samples

def transcribe(audio,raw=False,lang=None,name="small",quality=None):
    if quality is None:quality={}
    quality.update(uncertain=True,notice="Keine klare Sprache erkannt.")
    samples=audio if isinstance(audio,np.ndarray) else decode_samples(audio,raw)
    if samples.size<1600 or np.max(np.abs(samples))<.003:return "",""
    if lang not in ("de","tr"):lang=None
    peak=float(np.max(np.abs(samples)))
    clipping=float(np.mean(np.abs(samples)>.995))
    quality["notice"]=("Mikrofon übersteuert – Eingangspegel senken." if clipping>.01 else "Sehr leise – Mikrofon und Abstand prüfen." if peak<.035 else "")
    samples=np.pad(samples*min(8.,.87/peak),(3200,4800) if lang=="tr" else (4000,6400))
    engine=recognizer(name)
    hints={"de":"Jarvis, öffne, Steam, PC, CPU, GPU","tr":"Jarvis, Erschaffer, Steam, Chrome, Spotify, Excel, Word, Paint, PC, CPU, GPU, Saat kaç, bilgisayarım"}
    parts,info=engine.transcribe(
        samples,language=lang,beam_size=3 if name=="turbo" or lang=="tr" else 5,
        temperature=0.0,vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=750,speech_pad_ms=350) if lang=="tr" else dict(threshold=.35,min_silence_duration_ms=850,speech_pad_ms=420),
        condition_on_previous_text=False,without_timestamps=(name=="turbo" or lang!="tr"),
        hotwords=hints.get(lang,"Jarvis, Steam, PC"))
    segments=list(parts)
    text=" ".join(p.text.strip() for p in segments).strip()
    text=re.sub(r"^(?P<prefix>(?:Jarvis[,.!]?\s+)?(?:öffne|starte)),\s+",r"\g<prefix> ",text,flags=re.I)
    weak_language=lang is None and info.language_probability<.25 and len(text.split())>1
    quality["uncertain"]=not text or weak_language or any(p.avg_logprob<-.95 or (p.no_speech_prob>.6 and p.avg_logprob<-.55) for p in segments)
    if quality["uncertain"] and not quality["notice"]:
        quality["notice"]="Unsicher erkannt – bitte prüfen." if text else "Keine deutliche Sprache erkannt."
    return text,info.language

@functools.lru_cache(None)
def speaker(lang):
    from piper import PiperVoice
    return PiperVoice.load(voices[lang]+".onnx")
def voice_fx(data,style="neon",intro=False):
    if style=="natural" and not intro:return data
    with wave.open(io.BytesIO(data),"rb") as f:
        rate=f.getframerate()
        if f.getnchannels()!=1 or f.getsampwidth()!=2:return data
        x=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(float)/32768
    if not len(x):return data
    if style!="natural":
        # Slightly lower pitch, modulated double and short metallic reflections.
        strong=style=="orbit"
        x=np.interp(np.arange(0,len(x),.945 if strong else .974),np.arange(len(x)),x)
        x=np.pad(x,(0,round(rate*.11)))
        i=np.arange(len(x));t=i/rate
        double=np.interp(i-rate*(.015+.0013*np.sin(2*np.pi*1.3*t)),i,x,left=0)
        edge=np.diff(x,prepend=0)
        x=x*(1+(.115 if strong else .047)*np.sin(2*np.pi*37*t))+(.20 if strong else .11)*double+.18*edge
        for delay,gain in [(.033,.07),(.071,.044)]:
            k=round(delay*rate)
            x[k:]+=x[:-k]*gain*(1.6 if strong else 1)
    if intro:
        tone=np.zeros(int(rate*.48))
        for start,hz in [(0,493.88),(.09,739.99),(.165,987.77)]:
            part=tone[int(start*rate):]
            t=np.arange(len(part))/rate
            part+=.085*np.sin(2*np.pi*hz*t)*np.minimum(1,t/.01)*np.exp(-14*t)*np.minimum(1,(len(part)/rate-t)/.03)
        x=np.concatenate([tone,x])
    x*=min(1,.93/max(.001,np.max(np.abs(x))))
    buf=io.BytesIO()
    with wave.open(buf,"wb") as w:
        w.setparams((1,2,rate,0,"NONE","not compressed"))
        w.writeframes((x*32767).astype("<i2").tobytes())
    return buf.getvalue()

settings_path=base_dir/"stimme.json"
def prefs():
    try:return validate(json.loads(settings_path.read_text(encoding="utf8")))
    except Exception:return dict(style="neon",greeting="de")
def validate(d):
    if d["style"] not in ("natural","neon","orbit","neural") or d["greeting"] not in ("de","tr","off"):raise ValueError()
    return dict(style=d["style"],greeting=d["greeting"])
def welcome(lang,hour):
    if lang=="tr":
        prefix="Günaydın" if 5<=hour<11 else "İyi günler" if 11<=hour<18 else "İyi akşamlar" if 18<=hour<23 else "Merhaba"
        return prefix+". Ben Jarvis. Komutlarını bekliyorum."
    prefix="Guten Morgen" if 5<=hour<11 else "Guten Tag" if 11<=hour<18 else "Guten Abend" if 18<=hour<23 else "Willkommen zurück"
    return prefix+". Hier ist Jarvis. Ich bin bereit."
def startup_voice():
    global greeting_text
    opts=prefs()
    lang=opts["greeting"]
    if lang=="off":return
    try:
        import winsound
        greeting_text=welcome(lang,datetime.datetime.now().hour)
        audio=say(greeting_text,lang,opts["style"],True)
        winsound.PlaySound(audio,winsound.SND_MEMORY|winsound.SND_NODEFAULT)
    except Exception as e:print("Begruessung:",e)
greeting_text=""

def say(text,lang,style=None,intro=False):
    buf=io.BytesIO()
    with wave.open(buf,"wb") as f:speaker(lang).synthesize_wav(text,f)
    return voice_fx(buf.getvalue(),style or prefs()["style"],intro)
import psutil as ps, shutil
latest={}
def sensors(root):
    fans=[];fields={}
    def visit(n,path):
        label=str(n.get("Text",""))
        key=str(n.get("SensorId","")).lower()
        desc=(" ".join(path)+" "+key).lower()
        gpu=any(x in desc for x in ["gpu","radeon","geforce"])
        cpu=any(x in desc for x in ["cpu","ryzen","intel core"])
        raw=str(n.get("Value","")).replace(",",".")
        match=re.search(r"-?\d+(?:\.\d+)?",raw)
        if match:
            v=round(float(match[0]),1)
            if ("rpm" in raw.lower() or "/fan/" in key) and 0<=v<=30000:
                fans.append(("GPU " if gpu else "")+label+" "+str(int(v))+" RPM")
            if ("°C" in raw or "/temperature/" in key) and 0<v<150:
                if gpu and label.lower() in ["gpu core","gpu temperature","gpu edge","gpu","gpu vrm core temperature edge"]:fields["gt"]=v
                elif cpu and re.search("package|tctl|tdie|cpu core|cpu die",label,re.I):fields["ct"]=max(fields.get("ct",0),v)
            if gpu and label.lower() in ["gpu core","gpu d3d 3d","gpu utilization","gpu 3d"] and ("%" in raw or "/load/" in key) and 0<=v<=100:
                fields["gpu"]=max(fields.get("gpu",0),v)
        for child in n.get("Children") or []:visit(child,path+[label])
    visit(root,[])
    return dict(fields,fans=fans)
def monitor():
    global latest
    last=None;proc={};hot={"ct":0,"gt":0}
    while True:
        try:
            now=time.monotonic()
            d=dict(cpu=ps.cpu_percent(),ram=ps.virtual_memory().percent,free=round(shutil.disk_usage(os.getenv("SystemDrive","C:")+"/").free/2**30,1),hours=round((time.time()-ps.boot_time())/3600,1))
            net=ps.net_io_counters()
            if last:
                dt=now-last[0]
                for k,attr in [("down","bytes_recv"),("up","bytes_sent")]:
                    d[k]=round(max(0,getattr(net,attr)-getattr(last[1],attr))*8/dt/1e6,2)
            last=now,net
            rates={};current={};memory={}
            for p in ps.process_iter(["name","cpu_times","create_time","memory_info"]):
                try:
                    c=p.info["cpu_times"];name=p.info["name"]
                    if not p.pid or not name:continue
                    mem=p.info["memory_info"]
                    if mem:memory[name]=memory.get(name,0)+mem.rss
                    if not c:continue
                    ident=p.pid,p.info["create_time"]
                    val=current[ident]=c.user+c.system
                    if ident in proc:rates[name]=rates.get(name,0)+max(0,val-proc[ident])*100/dt/(ps.cpu_count() or 1)
                except (ps.Error,OSError):pass
            if memory:
                n,v=max(memory.items(),key=lambda item:item[1])
                d["ramtop"]=f"{n} {v/1048576:.0f} MiB"
            proc=current
            d["top"]=[f"{n} {v:.1f} %" for n,v in sorted(rates.items(),key=lambda x:-x[1])[:3] if v>=0.05]
            try:
                with local.open("http://127.0.0.1:8085/data.json",timeout=.7) as r:d.update(sensors(json.loads(r.read(3000000))))
            except Exception:pass
            d["alerts"]=[]
            for key,limit in [("ct",85),("gt",85)]:
                hot[key]=hot[key]+1 if d.get(key,0)>=limit else 0
                if hot[key]>=2:d["alerts"].append(("CPU" if key=="ct" else "GPU")+" "+str(d[key])+" °C")
            latest=dict(d,stamp=time.monotonic())
        except Exception as e:print("Monitor",e)
        time.sleep(2)
def snapshot():
    d=latest
    return d if time.monotonic()-d.get("stamp",-100)<9 else {}
def demand(q,hint):
    x=normalized(q)
    if re.search(r"\b(notiz|not al|merke dir|notiere|offne|starte|ac)\b",x):return
    if re.search(r"(pc|computer|rechner|system).{0,26}(langsam|ruckelt|lahm)|was (frisst|zieht|braucht|verbraucht).{0,16}(leistung|ressourcen|ram|cpu)|bilgisayar.*yavas|was bremst meinen",x):
        x+=" en cok kaynak" if "bilgisayar" in x else " am meisten leistung"
    if not re.search(r"am meisten|die meiste|meisten|hochste|was belastet|was bremst|wer belastet|en cok|en fazla|en yuksek",x):return
    if not re.search(r"\b(cpu|arbeitsspeicher|ram|prozessor|leistung|ressourcen|pc|computer|rechner|gpu|grafikkarte|islemci\w*|belle\w*|bilgisayar\w*|kaynak\w*|ekran kart\w*)\b",x):return
    tr=bool(re.search("en cok|en fazla|en yuksek",x))
    d=snapshot()
    def t(de,trtext):return trtext if tr else de
    a=[]
    cpu=bool(re.search("cpu|prozessor|islemci",x))
    ram=bool(re.search(r"arbeitsspeicher|\bram\b|belle",x))
    gpu=bool(re.search("gpu|grafikkarte|ekran kart",x))
    if gpu:a.append(t("GPU-Last pro Programm kann ich noch nicht messen.","Program başına ekran kartı kullanımını henüz ölçemiyorum."))
    both=not(cpu or ram or gpu)
    if cpu or both:
        if d.get("top"):
            name,percent=d["top"][0].removesuffix(" %").rsplit(" ",1)
            name=name.removesuffix(".exe")
            percent=percent.replace(".",",")
            a.append(t(f"Von den sichtbaren Prozessen nutzt {name} mit {percent} Prozent am meisten CPU.",f"Görünen işlemler arasında en çok işlemci kullanan {name}, yüzde {percent}."))
        else:a.append(t("Noch keine CPU-Messung.","İşlemci ölçümü henüz yok."))
    if ram or both:
        if d.get("ramtop"):a.append(t("Höchster RAM-Verbrauch: ","En yüksek bellek kullanımı: ")+d["ramtop"].replace(".exe","")+".")
        else:a.append(t("Noch keine RAM-Messung.","Bellek ölçümü henüz yok."))
    return dict(query=q,answer=" ".join(a),action="none",value="",lang="tr" if tr else "de")

def extra(q,hint):
    x=q.casefold().replace("ı","i").replace("\u0307","")
    if re.search(r"\b(notiz|not al|merke dir|notiere|öffne|starte|aç)\b",x):return
    tr=bool(re.search("sicak|işlemci|ekran kart|kullanim|hangi|internet hiz|durum|kaç|fani|nasıl|nasil|yük|bilgisayar",x)) or hint=="tr"
    d=snapshot()
    def t(a,b):return b if tr else a
    def val(k,unit):return str(d[k])+unit if k in d else t("nicht verfügbar","veri yok")
    if re.search(r"lüfter|drehzahl|\bfan\w*|rpm",x):a=", ".join(d.get("fans",[])) or t("Keine Lüfterdaten verfügbar.","Fan verisi yok.")
    elif re.search("prozess(?!or)|welche.*programm|hangi.*program|en çok|was belastet",x):
        a=t("Sichtbare Prozesse nach CPU-Last: ","En yüksek işlemci kullanımı: ")+(", ".join(d.get("top",[])) or t("noch keine Daten","veri yok"))
    elif re.search("internet|netzwerk|download|upload|speedtest|ağ h",x):
        a=t("Aktueller Netzwerkverkehr. Download ","Anlık ağ trafiği. İndirme ")+val("down"," Mbit/s")+t(", Upload ",", yükleme ")+val("up"," Mbit/s")+t(". Für einen Leitungstest klicke auf Speedtest.",". Hat testi için Speedtest düğmesine bas.")
    elif re.search("temperatur|warm|heiss|sicak|gpu|grafikkarte|ekran kart|überhitz",x):
        a="CPU "+val("ct"," °C")+", GPU "+val("gt"," °C")+t(", GPU-Auslastung ",", GPU yükü ")+val("gpu"," %")
    else:return
    return dict(query=q,answer=a,action="none",value="",lang="tr" if tr else "de")

def status_answer(q,hint):
    import ctypes as c, shutil
    x=re.sub(r"[\W_]+"," ",q.casefold().replace("ı","i").replace("\u0307","")).strip()
    tr=bool(re.search(r"bilgisayar|durum|kullanim|işlemci|bellek|boş|ne kadar|kaç|açik|sicaklik|ekran kart",x))
    if not tr and hint=="tr" and not re.search("mein|wie|auslastung|laufzeit|speicher",x):tr=True
    if re.search(r"\b(?:öffne|starte|notiz|not al|merke dir|notiere|timer|aç)\b",x):return
    if not re.search(r"\b(?:pc|computer|system|rechner|cpu|ram|arbeitsspeicher|festplatte|speicherplatz|prozessor|laufzeit|gpu|grafikkarte|disk|bilgisayar\w*|işlemci\w*|bellek\w*|ekran kart\w*|sistem\w*|status|systemstatus|pcstatus|systemauslastung)\b",x):return
    if not re.search(r"status|zustand|auslastung|belegt|genutzt|speicherplatz|frei|laufzeit|wie lange|wie geht|wie läuft|wie steht|durum|kullanim|kullaniliyor|boş|ne kadar|açik|temperatur|heiss|sicak|^cpu$|^ram$",x):return
    def answer(a,b):return dict(lang="tr" if tr else "de",query=q,action="none",value="",answer=b if tr else a)
    if re.search("grafikkarte|gpu|temperatur|heiss|sicak|ekran kart",x):
        return answer("GPU-Werte und Temperaturen kann ich noch nicht auslesen.","Ekran kartı verilerini ve sıcaklıkları henüz okuyamıyorum.")
    k=c.WinDLL("kernel32",use_last_error=True)
    U=c.c_ulonglong
    def sample():
        i,a,b=U(),U(),U()
        if not k.GetSystemTimes(c.byref(i),c.byref(a),c.byref(b)):raise c.WinError()
        return i.value,a.value+b.value
    i,t=sample();time.sleep(.5);j,u=sample()
    if u<=t:raise RuntimeError("CPU")
    cpu=max(0,min(100,round(100*(1-(j-i)/(u-t)))))
    mem=(U*8)();mem[0]=64
    if not k.GlobalMemoryStatusEx(c.byref(mem)):raise c.WinError()
    ram=mem[0]>>32
    drive=os.getenv("SystemDrive","C:")
    free=round(shutil.disk_usage(drive+"/").free/2**30,1)
    k.GetTickCount64.restype=U
    h,m=divmod(k.GetTickCount64()//60000,60)
    values=[
      (f"CPU bei {cpu} Prozent.",f"İşlemci kullanımı yüzde {cpu}."),
      (f"Arbeitsspeicher zu {ram} Prozent belegt.",f"Bellek kullanımı yüzde {ram}."),
      (f"Auf {drive[0]} sind {free:g} Gigabyte frei.",f"{drive[0]} sürücüsünde {free:g} gigabayt boş alan var."),
      (f"Windows läuft seit {h} Stunden und {m} Minuten.",f"Windows {h} saat {m} dakikadır çalışıyor.")]
    selected=[v for v,r in zip(values,["cpu|prozessor|işlemci","ram|arbeitsspeicher|bellek","festplatte|speicherplatz|disk|boş alan|frei auf","laufzeit|wie lange|açik"]) if re.search(r,x)]
    return answer(*[" ".join(v[n] for v in selected or values).replace(str(free),str(free).replace(".",",")) for n in range(2)])

from urllib.parse import quote, urlencode
import unicodedata
def normalized(s):
    return " ".join("".join(c for c in unicodedata.normalize("NFKD",s.casefold().replace("ı","i")) if not unicodedata.combining(c)).replace("’","'").split())
def discover():
    paths={}
    def add(name,path):
        if path.is_file() or (name=="Paint" and path.name=="mspaint.exe" and path.parent.name=="WindowsApps" and os.path.lexists(path)):paths.setdefault(name,path)
    for name,file in zip(["Rechner","Editor","Paint"],["calc.exe","notepad.exe","mspaint.exe"]):
        add(name,Path(os.environ["SystemRoot"])/"System32"/file)
    for key in ["ProgramFiles","ProgramFiles(x86)","ProgramW6432"]:
        if not os.getenv(key):continue
        base=Path(os.environ[key])
        for name,path in {"Steam":"Steam/Steam.exe","Chrome":"Google/Chrome/Application/chrome.exe","Edge":"Microsoft/Edge/Application/msedge.exe","Firefox":"Mozilla Firefox/firefox.exe","VLC":"VideoLAN/VLC/vlc.exe","Word":"Microsoft Office/root/Office16/WINWORD.EXE","Excel":"Microsoft Office/root/Office16/EXCEL.EXE","PowerPoint":"Microsoft Office/root/Office16/POWERPNT.EXE","Outlook":"Microsoft Office/root/Office16/OUTLOOK.EXE"}.items():add(name,base/path)
    base=Path(os.environ["LOCALAPPDATA"])
    add("Spotify",Path(os.environ["APPDATA"])/"Spotify/Spotify.exe")
    add("Chrome",base/"Google/Chrome/Application/chrome.exe")
    add("VS Code",base/"Programs/Microsoft VS Code/Code.exe")
    for path in sorted((base/"Discord").glob("app-*/Discord.exe"),reverse=True):add("Discord",path)
    add("Paint",Path.home()/"AppData/Local/Microsoft/WindowsApps/mspaint.exe")
    return paths
programs=discover()
aliases={normalized(n):n for n in ["Steam","Chrome","Edge","Firefox","VLC","Word","Excel","PowerPoint","Outlook","Spotify","Discord","VS Code","Rechner","Editor","Paint","YouTube","Google","Downloads"]}
aliases.update({"google chrome":"Chrome","microsoft edge":"Edge","power point":"PowerPoint","vs code":"VS Code","notepad":"Editor","not defteri":"Editor","not defterini":"Editor","taschenrechner":"Rechner","calculator":"Rechner","hesap makinesini":"Rechner","hesap makinesi":"Rechner","download ordner":"Downloads","download-ordner":"Downloads","indirilenler":"Downloads","indirilenleri":"Downloads","you tube":"YouTube","stim":"Steam","krom":"Chrome","microsoft word":"Word","microsoft excel":"Excel"})
def direct(q):
    text=re.sub(r"^(?:hey\s+)?jarvis[\s,.:!]+","",q.strip(),flags=re.I).strip().rstrip(" .!?")
    x=normalized(text)
    def reply(msg,tr=False):
        return dict(query=q,lang="tr" if tr else "de",answer=msg,action="none",value="")
    if x in ["programme","welche programme kannst du offnen","uygulamalar","hangi programlari acabilirsin"]:
        return reply(", ".join(sorted(programs))+ ", Downloads, YouTube, Google",x.startswith(("uygu","hangi")))
    m=re.fullmatch(r"(?:suche (?:im internet |im netz |bei google |auf youtube |auf wikipedia )?(?:nach )?|google |youtube suche )(.+)",text,re.I)
    mt=re.fullmatch(r"(?:internette|google'da|youtube'da|vikipedi'de) (.+?) ara",text,re.I)
    if m or mt:
        tr=bool(mt);topic=(m or mt)[1].strip()
        if x.startswith(("suche auf wikipedia","vikipedi")):
            lang="tr" if tr else "de"
            url="https://"+lang+".wikipedia.org/w/api.php?"+urlencode(dict(action="query",generator="search",gsrsearch=topic,gsrlimit=1,gsrnamespace=0,prop="extracts",explaintext=1,exintro=1,exsentences=3,format="json",formatversion=2))
            try:
                with urlopen(Request(url,headers={"User-Agent":"JarvisDesktop/0.8 (personal local voice assistant; Python urllib)"}),timeout=10) as res:
                    page=json.load(res)["query"]["pages"][0]
                answer=page["extract"].strip()[:850]
                if not answer:raise ValueError
                return dict(reply(answer,tr),source="https://"+lang+".wikipedia.org/?curid="+str(int(page["pageid"])))
            except Exception:return reply("Vikipedi erişilemedi veya sonuç yok." if tr else "Wikipedia ist nicht erreichbar oder hat keinen passenden Eintrag.",tr)
        yt=x.startswith(("suche auf youtube","youtube"))
        url=("https://www.youtube.com/results?search_query=" if yt else "https://www.google.com/search?q=")+quote(topic,safe="")
        if webbrowser.open(url):return reply("Arama açıldı." if tr else "Ich habe die Suche geöffnet.",tr)
        return reply("Tarayıcı açılamadı." if tr else "Browser konnte nicht geöffnet werden.",tr)
    de=re.fullmatch(r"(?:(?:kannst du |konntest du )?(?:bitte )?(?:offne|starte|oeffne) (?:mir )?(?:bitte )?(.+?)|(?:kannst du |konntest du )?(?:mir )?(?:bitte )?(.+?) (?:offnen|starten))(?: bitte)?",x)
    tr=re.fullmatch(r"(?:lutfen )?(.+?) (?:ac|baslat|acar misin|baslatir misin)(?: lutfen)?",x)
    if not de and not tr:return
    items=re.split(r"\s+(?:und|ve)\s+|,\s*",(de[1] or de[2]) if de else tr[1])
    names=[]
    for item in items:
        key=re.sub(r"^(?:den|meinen|das|die|meine) ","",item)
        if tr:key=re.sub(r"'(?:yi|yu|i|u)$","",key)
        name=aliases.get(key)
        if not name or (name not in programs and name not in ("Google","YouTube","Downloads")) or len(items)>4:
            return reply("Uygulama bulunamadı. 'Uygulamalar' yaz." if tr else "Kein eindeutiger Treffer. Sag „Programme“ für die Liste.",bool(tr))
        if name not in names:names.append(name)
    done=[];failed=[]
    for name in names:
        try:
            if name in programs:subprocess.Popen([str(programs[name])],cwd=str(programs[name].parent))
            elif name=="Downloads":os.startfile(str(Path.home()/"Downloads"))
            elif not webbrowser.open({"Google":"https://www.google.com/","YouTube":"https://www.youtube.com/"}[name]):raise OSError()
            done.append(name)
        except OSError:failed.append(name)
    return reply((("Başlatılıyor: " if tr else "Ich starte ")+", ".join(done)+". " if done else "")+(("Açılamadı: " if tr else "Start fehlgeschlagen: ")+", ".join(failed) if failed else ""),bool(tr))

def creator_reply(q):
    x=re.sub(r"[^a-z0-9 ]"," ",normalized(q))
    x=" ".join(x.split())
    x=re.sub(r"^(?:(?:hey|hallo|merhaba|jarvis|bitte|sag mir|sag mal|bana soyle) )+","",x)
    x=re.sub(r" (?:jarvis|bitte)$","",x)
    de=r"(?:wer (?:ist (?:eigentlich )?dein (?:erschaffer|schopfer|entwickler|programmierer)|hat dich (?:eigentlich )?(?:erschaffen|geschaffen|entwickelt|programmiert|gebaut|gemacht))|von wem wurdest du (?:erschaffen|entwickelt|programmiert)|sag (?:mir )?dass ich dein erschaffer bin|bin ich dein erschaffer|wer bin ich fur dich)"
    tr=r"(?:(?:seni )?kim (?:yaratti|yapti|gelistirdi|programladi|tasarladi)|(?:senin )?(?:yaraticin|gelistiricin|yapimcin) kim(?:dir)?|seni (?:yaratan|yapan|gelistiren) kim(?:dir)?|ben senin icin kimim)"
    if re.fullmatch(de,x):lang,text="de","Ich bin Jarvis, ein mit KI-Unterstützung entwickeltes Lernprojekt."
    elif re.fullmatch(tr,x):lang,text="tr","Ben Jarvis, yapay zekâ desteğiyle geliştirilen bir öğrenme projesiyim."
    else:return
    return dict(query=q,answer=text,lang=lang,action="none",value="")

def web_result(q,tr,msg,source=""):
    return dict(query=q,lang="tr" if tr else "de",answer=msg,action="none",value="",source=source)
def google_query(text):
    text=text.replace("’","'")
    if re.match(r"^(?:suche? (?:auf |bei )?(?:youtube|wikipedia)|youtube suche|öffne google$)",text,re.I):return
    if len(text)>400:return
    german=re.fullmatch(r"(?:(?:kannst|könntest) du )?(?:bitte )?(?:google|googel|googlele|google doch|such[e]?)(?: (?:mal|bitte|doch|für mich|mir|auf google|bei google|mit google|im internet|im netz|nach|den begriff))*[ ,:]+(.+)",text,re.I)
    turkish=re.fullmatch(r"(?:benim için |bana )?(?:google[' ]?(?:da|de)|internette)\s+(.+?)\s+(?:ara|arar mısın|araştır)",text,re.I)
    if not turkish:turkish=re.fullmatch(r"(.+?)\s+google[' ]?(?:da|de)\s+(?:ara|arar mısın)",text,re.I)
    if not turkish and re.match(r"^google(?:[\x27 ]?(?:da|de))\\s",text,re.I):return
    if turkish:return turkish[1],True
    if german:return german[1],False
    m=re.fullmatch(r"(?:kannst du |könntest du )?(?:bitte |für mich )*(.+?) (?:googeln|googlen|bei google suchen|auf google suchen)",text,re.I)
    if m:return m[1],False
def weather_request(text):
    x=normalized(text)
    if re.search(r"\b(?:notiz|merke dir|not al|notiere|timer|offne|starte|suche|google|youtube|wikipedia|ubersetze|schreibe|erklare)\b",x):return
    tr=bool(re.search(r"\b(?:hava|havalar|yagmur|yagacak|kar yag|kac derece|semsiye)\b",x))
    if not tr and not re.search(r"\b(?:wetter|wetterbericht|wettervorhersage|regnet|regnen|schneit|schneien|regenschirm|wie (?:warm|kalt)|wie viel grad|wieviel grad)\b",x):return
    if re.search(r"\b(?:cpu|gpu|prozessor|grafikkarte|pc|islemci|ekran kart\w*|computer|zimmer|motor|rechner|wasser|bilgisayar\w*)\b",x):return
    if re.search(r"\b(gestern|woche|wochenende|dun|hafta|montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag|pazartesi|sali|carsamba|persembe|cuma|cumartesi|pazar)\b",x):return tr,-1,""
    day=2 if re.search(r"\b(?:ubermorgen|obur gun|yarindan sonra)\b",x) else 1 if re.search(r"\b(?:morgen|yarin)\b",x) and "heute morgen" not in x else 0
    if re.search(r"\bsam\s*sun(?:g)?(?:[' ]?(?:da|de|ta|te|daki|deki|un|in))?\b",x) and not re.search(r"\b(?:galaxy|handy|smartphone|app|telefon\w*|tablet|samsung s\d+|fernseher|watch)\b",x):
        return tr,day,"Samsun"
    place=""
    if tr:
        y=re.sub(r"\b(?:yarından sonra|öbür gün|yarın|bugün|şu an|acaba|lütfen|bana|yarin|bugun)\b"," ",text.replace("’","'"),flags=re.I).strip()
        m=re.search(r"(?:^| )([\w-]+(?: [\w-]+){0,2})'(?:da|de|ta|te)\b",y,re.I)
        if m:place=m[1].split()[-1]
        else:
            m=re.match(r"^(.+?)\s+(?:hava|yağmur|kaç derece|kar yağ)",y,re.I)
            if m:
                place=m[1].strip()
                if normalized(place) in ("burada","disarida","sence","su anda","simdi","hava","bizde","buralarda"):place=""
                elif normalized(place) in ("istanbulda","ankarada","izmirde","antalyada","bursada","berlinde","almanyada"):place=place[:-2]
            else:
                m=re.search(r"\b(?:hava durumu|hava nasıl)\s+([\w-]+)$",y,re.I)
                if m and normalized(m[1]) not in ("nasil","olacak","nedir","ne"):place=m[1]
    else:
        m=re.search(r"\b(?:in|für|aus|bei)\s+(.+)",text,re.I)
        if m:place=re.split(r"\s+(?:heute|morgen|übermorgen|gerade|aktuell|jetzt|bitte|aus|sein|werden|und|am|zu erwarten|regnen|schneien|ist|wird)\b",m[1],flags=re.I)[0].strip()
        else:
            m=re.match(r"^wetter(?:bericht)?\s+(.+)$",text,re.I)
            if m:place=re.sub(r"\b(?:heute|morgen|übermorgen|jetzt|bitte)\b","",m[1],flags=re.I).strip()
    if normalized(place) in ("mir","uns","hier","mich","mir zu hause"):place=""
    return tr,day,place.strip(" ,") or DEFAULT_CITY
def fetch_weather(place,tr):
    def get(endpoint,params):
        req=Request(endpoint+"?"+urlencode(params),headers={"User-Agent":"JarvisDesktop/0.12"})
        with urlopen(req,timeout=8) as r:return json.load(r)
    if normalized(place)=="samsun":
        lat,lon=41.27976,36.33610
        place="Samsun, Türkiye" if tr else "Samsun, Türkei"
    else:
        cities=get("https://geocoding-api.open-meteo.com/v1/search",dict(name=place,count=1,language="tr" if tr else "de")).get("results") or []
        if not cities:raise ValueError("place")
        city=cities[0];lat,lon=city["latitude"],city["longitude"]
        place=city["name"]+(", "+city["country"] if city.get("country") else "")
    return place,get("https://api.open-meteo.com/v1/forecast",dict(latitude=lat,longitude=lon,timezone="auto",forecast_days=3,current="temperature_2m,weather_code",daily="weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"))
def weather_reply(q,tr,day,place):
    def t(de,tu):return tu if tr else de
    def desc(code):
        for codes,de,tu in [([0],"klar","açık"),([1],"überwiegend klar","çoğunlukla açık"),([2],"teilweise bewölkt","parçalı bulutlu"),([3],"bedeckt","kapalı"),([45,48],"Nebel","sisli"),([51,53,55],"Nieselregen","çisenti"),([56,57,66,67],"gefrierender Regen","donan yağmur"),([61,63,65],"Regen","yağmurlu"),([71,73,75,77,85,86],"Schnee","karlı"),([80,81,82],"Regenschauer","sağanak yağışlı"),([95,96,99],"Gewitter","gök gürültülü")]:
            if code in codes:return t(de,tu)
        return t("Wetterlage unbekannt","hava durumu bilinmiyor")
    def reply(msg):return web_result(q,tr,msg,"https://open-meteo.com/")
    if day<0:return reply(t("Ich kann heute, morgen und übermorgen abrufen.","Bugün, yarın ve öbür gün için tahmin verebilirim."))
    try:
        city,w=fetch_weather(place,tr)
        d=w["daily"];now=w["current"]
        low=round(d["temperature_2m_min"][day]);high=round(d["temperature_2m_max"][day])
        rain=d["precipitation_probability_max"][day]
        label=t(["Heute","Morgen","Übermorgen"][day],["Bugün","Yarın","Öbür gün"][day])
        msg=city+". "
        if day==0:
            deg=round(now["temperature_2m"]);sky=desc(now["weather_code"])
            msg+=t(f"Aktuell {deg} Grad, {sky}. ",f"Şu anda {deg} derece, {sky}. ")
        sky=desc(d["weather_code"][day])
        msg+=t(f"{label} {low} bis {high} Grad, {sky}.",f"{label} {low} ile {high} derece arasında, {sky}.")
        if rain is not None:msg+=t(f" Höchste Niederschlagswahrscheinlichkeit: {round(rain)} Prozent.",f" En yüksek yağış ihtimali yüzde {round(rain)}.")
        return reply(msg)
    except Exception as e:
        if str(e)=="place":return reply(t("Diesen Ort finde ich nicht. Nenne bitte die Stadt.", "Bu yeri bulamadım. Şehir adını söyler misin?"))
        return reply(t("Der Wetterabruf für "+place+" ist fehlgeschlagen. Bitte später erneut versuchen.",place+" için hava bilgisi alınamadı. Lütfen sonra tekrar dene."))
def online(q):
    text=re.sub(r"^(?:hey\s+)?jarvis[\s,.:!]+","",q.strip(),flags=re.I).strip().rstrip(" .!?")
    g=google_query(text)
    if g:
        topic,tr=g
        link="https://www.google.com/search?"+urlencode({"q":topic})
        try:opened=webbrowser.open_new_tab(link)
        except Exception:opened=False
        msg=("Google'da arıyorum: " if tr else "Ich suche bei Google nach ")+topic if opened else ("Arama bağlantısı hazır." if tr else "Hier ist der Link zur Suche.")
        return web_result(q,tr,msg,link)
    params=weather_request(text)
    if params:
        if params[2]=="Samsun":q=re.sub(r"\bsam\s*sung?(?=\b|da\b|de\b|ta\b|te\b)", "Samsun",q,flags=re.I)
        return weather_reply(q,*params)

from contextlib import contextmanager, closing


@contextmanager
def memory_db():
    """Transaktion abschließen und die Datenbankdatei unter Windows freigeben."""
    with closing(sqlite3.connect(base_dir / "jarvis-memory.sqlite3", timeout=5)) as db:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS facts (text TEXT PRIMARY KEY)")
            db.execute("CREATE TABLE IF NOT EXISTS corrections (wrong TEXT PRIMARY KEY, right TEXT NOT NULL)")
            yield db


def memory_rows(table):
    with memory_db() as db:
        return db.execute("SELECT * FROM "+table+" ORDER BY rowid DESC LIMIT 50").fetchall()

def improve(q,hint):
    x=normalized(q).strip(" .!?")
    tr=hint=="tr" or bool(re.search(r"\b(hatirla|unut|duzelt|notlarim|hakkimda|kilitle|kapat)\b",x))
    def reply(a,action="none",value=""):
        return dict(query=q,lang="tr" if tr else "de",answer=a,action=action,value=value)
    m=re.match(r"^(?:korrigiere|duzelt|düzelt)\s+(.+?)\s+(?:zu|als|yerine)\s+(.+)$",q,re.I)
    if m:
        with memory_db() as db:db.execute("INSERT OR REPLACE INTO corrections VALUES (?,?)",(m[1].strip()[:100],m[2].strip()[:100]))
        return reply("Düzeltme kaydedildi." if tr else "Wortkorrektur gespeichert.")
    m=re.match(r"^(?:merke dir|hatırla|hatirla)[: ]+(.+)",q,re.I)
    if m:
        with memory_db() as db:db.execute("INSERT OR IGNORE INTO facts VALUES (?)",(m[1][:500],))
        return reply("Hatırlayacağım." if tr else "Das merke ich mir dauerhaft.")
    if x in ("was weisst du uber mich","was weißt du uber mich","benim hakkimda ne biliyorsun"):
        return reply("; ".join(r[0] for r in memory_rows("facts")) or ("Henüz kayıt yok." if tr else "Ich habe noch keine Erinnerungen gespeichert."))
    if x in ("vergiss alle erinnerungen","tum hatiralari unut"):
        with memory_db() as db:db.execute("DELETE FROM facts")
        return reply("Erinnerungen gelöscht." if not tr else "Hatıralar silindi.")
    if x in ("meine notizen","lies meine notizen","notlarim"):
        return reply(NOTES.read_text(encoding="utf8")[-1500:] if NOTES.exists() else "Keine Notizen vorhanden.")
    if x in ("pc sperren","computer sperren","bilgisayari kilitle"):
        return reply("Bitte bestätigen." if not tr else "Lütfen onayla.","lockpc")
    m=re.fullmatch(r"(?:schliesse|beende) (.+)|(.+) kapat",x)
    if m:
        name=aliases.get(m[1] or m[2]); path=programs.get(name)
        if path:return reply("Ungespeicherte Daten können verloren gehen. Bitte bestätigen." if not tr else "Kaydedilmemiş veriler kaybolabilir. Onayla.","closeapp",name)
    return None

def local_command(q,hint=""):
    enhanced=improve(q,hint)
    if enhanced:return enhanced
    for wrong,right in memory_rows("corrections"):
        q=re.sub(r"(?<!\w)"+re.escape(wrong)+r"(?!\w)",lambda _:right,q,flags=re.I)

    params=weather_request(q)
    if params:return weather_reply(q,*params)
    key=re.sub(r"^(?:hey )?jarvis[, ]+","",normalized(q)).strip(" .?!")
    key={"wieviel wo ist es":"wie viel uhr ist es","wie viel wo ist es":"wie viel uhr ist es","satkac":"saat kac","saatkac":"saat kac","sat kac":"saat kac","wieviel uhr ist das":"wie viel uhr ist es","wie viel uhr ist das":"wie viel uhr ist es"}.get(key,key)
    if key in ("wie spat ist es","wie viel uhr ist es","wieviel uhr ist es","uhrzeit","saat kac","saat kac oldu","saat su an kac","welcher tag ist heute","welches datum haben wir","bugun gunlerden ne","bugun ayin kaci"):
        tr=key.startswith(("saat","bugun"))
        now=datetime.datetime.now()
        if key.startswith(("welch","bugun")):
            days=("Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar" if tr else "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag").split()
            months=("Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık" if tr else "Januar Februar März April Mai Juni Juli August September Oktober November Dezember").split()
            answer=(f"Bugün {now.day} {months[now.month-1]} {now.year}, {days[now.weekday()]}." if tr else f"Heute ist {days[now.weekday()]}, der {now.day}. {months[now.month-1]} {now.year}.")
        else:answer=now.strftime("Saat %H:%M." if tr else "Es ist %H Uhr %M.")
        return dict(query=q,lang="tr" if tr else "de",answer=answer,action="none",value="")
    if key in ("wer ist der erschaffer","wer ist deine schaffer","wer ist dein schaffer","wer ist deine erschaffer"):return dict(creator_reply("Wer ist dein Erschaffer?"),query=q)
    origin=creator_reply(q)
    if origin:return origin
    if normalized(q).strip(" .?!") in ("welche programme kannst du offnen","welche programme kann ich offnen","was fur programme kannst du offnen","welche programme gibt es","hangi programlari acabilirsin"):return direct("Programme" if "hangi" not in q.lower() else "uygulamalar")
    if re.search(r"^(und |peki )?(der |die |das )?(ram|arbeitsspeicher|cpu|prozessor|gpu|bellek|islemci)[ ?.]*$",normalized(q)) and time.monotonic()-getattr(local_command,"last_load",-100)<40:
        follow=demand(q+(" en cok" if hint=="tr" or normalized(q).startswith("peki") else " am meisten"),hint)
        if follow:return dict(follow,query=q)
    command=direct(q)
    if command:return command
    report=demand(q,hint)
    if report:local_command.last_load=time.monotonic()
    else:report=extra(q,hint) or status_answer(q,hint)
    if report:return report
    q=q.strip().rstrip(".!?")
    if not q:raise ValueError("Keine Sprache erkannt")
    def result(lang,a,v=""):
        return dict(query=q,lang=lang,answer="",action=a,value=v)
    x=re.sub(r"^jarvis[, ]+","",q.lower()).strip()
    for a,de,tr in [("calculator","rechner","hesap makinesini"),("paint","paint","paint"),("editor","editor","not defterini")]:
        if x in (de+" öffnen","öffne "+de,"öffne den "+de,"öffne "+de+" bitte"):return result("de",a)
        if x in (tr+" aç",tr+" açar mısın","hesap makinesi aç" if a=="calculator" else tr+" aç"):return result("tr",a)
    m=re.match(r"^(notiz|not al|merke dir)[: ]+(.+)",q,re.I)
    if m:return result("tr" if m[1].lower()=="not al" else "de","note",m[2])
    if x in ["timer stoppen","sayacı durdur"]:return result("tr" if x.startswith("s") else "de","cancel")
    m=re.fullmatch(r"(?:timer )?(\d+) (sekunden?|minuten?|saniye|dakika)(?: sayaç)?",x)
    if m:return result("tr" if m[2] in ["saniye","dakika"] else "de","timer",int(m[1])*(60 if m[2].startswith(("min","dak")) else 1))
    return None

def execute(d):
    a=d["action"]
    if a in APPS:subprocess.Popen([str(Path(os.environ["SystemRoot"])/"System32"/APPS[a])])
    elif a=="lockpc":
        import ctypes
        if not ctypes.windll.user32.LockWorkStation():raise OSError("Lock failed")
    elif a=="closeapp":
        path=programs.get(d.get("value"))
        if not path:raise ValueError
        for proc in ps.process_iter(["exe"]):
            try:
                if proc.info["exe"] and os.path.normcase(proc.info["exe"])==os.path.normcase(str(path)):proc.terminate()
            except (ps.NoSuchProcess,ps.AccessDenied):pass
    elif a=="note" and isinstance(d["value"],str) and d["value"].strip():
        with NOTES.open("a",encoding="utf8") as f:f.write(d["value"][:2000]+"\n")
    else:raise ValueError
    return {"ok":True}

class Handler(BaseHTTPRequestHandler):
    def send(self,data,kind="application/json",status=200):
        if not isinstance(data,bytes):data=json.dumps(data).encode()
        self.send_response(status)
        for k,v in [("Content-Type",kind),("Content-Length",str(len(data))),("Cache-Control","no-store"),("X-Frame-Options","DENY")]:self.send_header(k,v)
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.headers.get("Host")!=HOST or self.path!="/":return self.send_error(404)
        self.send(PAGE.encode(),"text/html; charset=utf-8")
    def do_POST(self):
        if self.headers.get("Host")!=HOST or self.headers.get("Origin")!="http://"+HOST or self.headers.get("X-Jarvis")!="1":return self.send_error(403)
        try:
            n=int(self.headers["Content-Length"])
            if not 0<n<4000000:raise ValueError
            raw=self.rfile.read(n)
            if self.path=="/model":return self.send(model_info())
            if self.path=="/switch":
                switch(json.loads(raw)["name"])
                return self.send({"ok":True})
            if self.path=="/speechprefs":
                data=json.loads(raw)
                if "mic" in data and isinstance(data["mic"],str):save_speech(mic=data["mic"][:240])
                if data.get("language") in ("de","tr","auto"):save_speech(language13=data["language"])
                if isinstance(data.get("fast"),bool):save_speech(fast=data["fast"])
                return self.send({"ok":True})
            if self.path=="/interrupt":return self.send(interrupt(raw,self.headers.get("X-Lang")))
            if self.path=="/brain":
                try:return self.send({"model":brain.model()})
                except Exception:return self.send({"model":"Ollama nicht erreichbar"})
            if self.path=="/stats":return self.send(snapshot())
            if self.path=="/preferences":return self.send(dict(prefs(),text=greeting_text))
            if self.path=="/settings":
                opts=validate(json.loads(raw))
                settings_path.write_text(json.dumps(opts),encoding="utf8")
                return self.send(opts)
            if self.path=="/sample":
                opts=validate(json.loads(raw))
                lang=opts["greeting"]
                return self.send(say(welcome(lang,datetime.datetime.now().hour),lang,opts["style"],True),"audio/wav")
            if self.path=="/act":return self.send(execute(json.loads(raw)))
            
            if self.path=="/profile":return self.send({"ready":bool(refs)})
            if self.path in ["/first","/learn"]:return self.send(learn(raw,self.path=="/first"))
            if self.path=="/fast":return self.send({"text":"Jarvis" if refs and matches(features(raw),refs) else ""})
            if self.path in ("/wake","/preview"):
                return self.send(timed_speech(raw,self.path=="/wake",self.headers.get("X-Lang"),self.headers.get("X-Compare")=="1"))
            if self.path=="/voice":
                result=timed_speech(raw,False,self.headers.get("X-Lang"))
                text,lang=result["text"],result["lang"]
                if result["uncertain"]:
                    return self.send(dict(query=text,lang=lang or "de",action="none",answer=result["notice"] or "Bitte wiederholen.",review=True))
                return self.send(ask(text,lang))
            if self.path=="/ask":return self.send(ask(json.loads(raw)["q"][:2000],json.loads(raw).get("lang","")))
            if self.path=="/say":return self.send(say(**json.loads(raw)),"audio/wav")
            self.send_error(404)
        except HTTPError as e:self.send({},status=e.code)
        except Exception as e:print(type(e).__name__,e);self.send({},status=502)


import asyncio
_original_say=say
def say(text,lang,style=None,intro=False):
    style=style or prefs()['style']
    if style=='neural':
        try:
            import edge_tts, tempfile, av
            async def generate(path):
                await edge_tts.Communicate(text[:1800], 'tr-TR-AhmetNeural' if lang=='tr' else 'de-DE-ConradNeural',rate='-5%',pitch='-8Hz').save(path)
            with tempfile.TemporaryDirectory() as folder:
                path=str(Path(folder)/'speech.mp3');asyncio.run(generate(path))
                with av.open(path) as f:
                    res=av.AudioResampler(format='s16',layout='mono',rate=24000)
                    chunks=[a.to_ndarray().tobytes() for frame in f.decode(audio=0) for a in res.resample(frame)]
                    chunks.extend(a.to_ndarray().tobytes() for a in res.resample(None))
                buf=io.BytesIO()
                with wave.open(buf,'wb') as w:w.setparams((1,2,24000,0,'NONE','not compressed'));w.writeframes(b''.join(chunks))
                return voice_fx(buf.getvalue(),'natural',intro)
        except Exception as e:print('Online-Stimme nicht verfügbar, Piper-Fallback:',e);style='natural'
    return _original_say(text,lang,style,intro)


import brain
from router import Router
class Local:
    command=staticmethod(local_command)
    weather=staticmethod(weather_request)
router=Router(Local(),lambda:memory_rows("facts"),lambda:memory_rows("corrections"))
ask=router.ask

def interrupt(raw,lang=None):
    if not 2000<=len(raw)<=192000:return dict(stop=False,text="")
    samples=decode_samples(raw,True)
    peak=float(np.max(np.abs(samples)))
    if peak<.003:return dict(stop=False,text="")
    samples=np.pad(samples*min(8.,.8/peak),(1600,3200))
    with model_lock:
        engine=recognizer("small" if active_model=="auto" else active_model)
        parts,_=engine.transcribe(samples,language=lang if lang in ("de","tr") else None,
            beam_size=3,temperature=0,condition_on_previous_text=False,
            without_timestamps=True,vad_filter=False,hotwords="Jarvis")
        segments=list(parts)
    text=" ".join(p.text.strip() for p in segments).strip()
    clear=all(p.avg_logprob>=-.75 and p.no_speech_prob<.5 for p in segments)
    return dict(stop=clear and is_stop(text),text=text)

def is_stop(text):
    words=" ".join(re.sub(r"[^\w ]"," ",normalized(text)).split())
    return bool(re.fullmatch(r"(?:(?:hey|hallo|ey) )?(?:jarvis|jarwis|jarviz|jervis|carvis|yarvis|jarviss|dscharvis|jarvice|cervis|ja wiss) (?:stopp?|dur)",words))

PAGE=Path(__file__).with_name("ui.html").read_text(encoding="utf-8-sig")
if __name__=="__main__":
    os.chdir(base_dir)
    print("JARVIS 3.0 | Datenordner:",base_dir,flush=True)
    if not Path("ready").exists():setup()
    else:
        try:request("tags",timeout=3)
        except OSError:setup()
        else:load_voices()
    desired=preferred_model()
    switch(desired)
    threading.Thread(target=monitor,daemon=True).start()
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    HOST="127.0.0.1:"+str(server.server_port)
    print("http://"+HOST," | Strg+C beendet Jarvis",flush=True)
    threading.Thread(target=startup_voice,daemon=True).start()
    webbrowser.open("http://"+HOST)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
