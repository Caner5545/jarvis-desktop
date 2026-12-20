"""Research from public search results and bounded excerpts. No local network reads."""
import re,json,html,socket,ssl,http.client,ipaddress,time
from html.parser import HTMLParser
from urllib.request import Request,urlopen
from urllib.parse import urlsplit,urlencode,quote,urljoin
from concurrent.futures import ThreadPoolExecutor
from brain import norm,reply,english_query
class PageText(HTMLParser):
    def __init__(self):super().__init__();self.skip=[];self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style","nav","footer","header","noscript","svg","aside"):self.skip.append(tag)
    def handle_endtag(self,tag):
        if tag in self.skip:self.skip=self.skip[:self.skip.index(tag)]
    def handle_data(self,data):
        if not self.skip and data.strip():self.parts.append(data.strip())
def topic_for(q):
    q=q.strip()
    q=re.sub(r"^(?:jarvis[ ,]+)?(?:recherchiere(?: bitte)?|finde heraus|google(?: mal)?|suche(?: im internet)?(?: nach)?|araştır|internette ara)\b[ :,-]*","",q,flags=re.I).strip() or q
    if re.search(r"mercedes|e\s*500",q,re.I):q=re.sub(r"\bb\s*(211|212|213)\b",r"W\1",q,flags=re.I)
    return q[:400]
def short_query(q,lang):
    stop=set(("was ist sind wie viel wieviel hat haben hatten wer wann wo warum welche welcher welchen der die das den dem des ein eine einer bitte mir kannst du sagen und" if lang!="tr" else "ne nedir nasil neden kim kac hangi var mi mu misin musun bana lutfen soyle ve").split())
    words=[w for w in re.findall(r"[\w-]+",q) if norm(w) not in stop]
    if lang=="tr":
        words=[re.sub(r"(?<=[aeıioöuü])nd[ae]ki$|(?<=[aeıioöuü])nd[ae]$","",w,flags=re.I) for w in words]
    return " ".join(words) or q
def search(q,lang,thorough=False):
    q=topic_for(q);err=[]
    short=short_query(q,lang)
    try:
        from ddgs import DDGS
        if not thorough:
            def quick(backend):
                try:
                    return [dict(title=str(x.get("title",""))[:160],url=str(x["href"]),snippet=str(x["body"])[:900]) for x in DDGS(timeout=4).text(q.strip("?! ."),backend=backend,max_results=4) if str(x.get("href","")).startswith("https://") and x.get("body")]
                except Exception as e:
                    return []
            with ThreadPoolExecutor(max_workers=2) as pool:
                batches=list(pool.map(quick,("brave","yahoo")))
            combined=[]
            for n in range(4):
                for batch in batches:
                    if n<len(batch) and not any(r["url"]==batch[n]["url"] for r in combined):
                        combined.append(batch[n])
            if len(combined)>=2:return combined[:4]
            # If fast providers are unavailable, retain broader search fallback.
        attempts=[(q,dict(max_results=4)),(short,dict(max_results=4,region={"tr":"tr-tr","de":"de-de","en":"us-en"}[lang]))]
        if short!=q:attempts.append((short,dict(max_results=4)))
        for query,opt in attempts:
            try:
                rows=[]
                for x in DDGS(timeout=7).text(query,**opt):
                    u=str(x.get("href",""))
                    if u.startswith("https://") and x.get("body") and not any(r["url"]==u for r in rows):
                        rows.append(dict(title=str(x.get("title",""))[:160],url=u,snippet=str(x["body"])[:900]))
                if rows:return rows[:4]
            except Exception as e:err.append(str(e))
    except ImportError as e:err.append(str(e))
    # Search encyclopedia with keywords and request readable introductions through the API.
    for l in dict.fromkeys((lang,"en")):
        for query in dict.fromkeys((short,q)):
            try:
                base="https://"+l+".wikipedia.org/w/api.php?"
                u=base+urlencode(dict(action="query",generator="search",gsrsearch=query,gsrlimit=4,prop="extracts",explaintext=1,exintro=1,exchars=1600,format="json",formatversion=2))
                with urlopen(Request(u,headers={"User-Agent":"JarvisResearch/3.0 (personal desktop assistant)"}),timeout=7) as f: hits=json.load(f).get("query",{}).get("pages",[])
                hits=sorted(hits,key=lambda h:h.get("index",999))
                rows=[dict(title="Wikipedia: "+h["title"],url="https://"+l+".wikipedia.org/wiki/"+quote(h["title"].replace(" ","_")),snippet=h["extract"][:900],api_text=h["extract"]) for h in hits if h.get("extract")]
                if rows:return rows[:4]
            except Exception as e:err.append(str(e))
            # Some endpoints return only search snippets.
            try:
                u=base+urlencode(dict(action="query",list="search",srsearch=query,srlimit=4,format="json"))
                with urlopen(Request(u,headers={"User-Agent":"JarvisResearch/3.0 (personal desktop assistant)"}),timeout=7) as f:hits=json.load(f)["query"]["search"]
                rows=[dict(title="Wikipedia: "+h["title"],url="https://"+l+".wikipedia.org/wiki/"+quote(h["title"].replace(" ","_")),snippet=html.unescape(re.sub("<[^>]+>","",h["snippet"]))) for h in hits]
                if rows:return rows
            except Exception as e:err.append(str(e))
    print("Websuche:", " | ".join(err) or "keine Treffer",flush=True);return []
def read_page(url,redirects=1):
    u=urlsplit(url)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.port not in (443,None):return ""
    a=socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM)
    if not a or any(not ipaddress.ip_address(x[4][0]).is_global for x in a):return ""
    ip=a[0][4][0]
    class Pinned(http.client.HTTPSConnection):
        def connect(self):
            raw=socket.create_connection((ip,443),timeout=4)
            try:self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
            except Exception:raw.close();raise
    c=Pinned(u.hostname,timeout=4,context=ssl.create_default_context())
    try:
        c.request("GET",quote(u.path or "/",safe="/%:@!$&()*+,;=-._~")+("?" +quote(u.query,safe="/%:@!$&()*+,;=-._~?") if u.query else ""),headers={"User-Agent":"JarvisResearch/3.0","Accept":"text/html","Accept-Encoding":"identity"})
        r=c.getresponse()
        if r.status in (301,302,303,307,308) and redirects and r.getheader("Location"):return read_page(urljoin(url,r.getheader("Location")),redirects-1)
        if r.status!=200 or "text/html" not in r.getheader("Content-Type",""):return ""
        parser=PageText();parser.feed(r.read(220000).decode("utf8","replace"))
        return " ".join(" ".join(parser.parts).split())[:50000]
    finally:c.close()
def safe(row):
    try:return row.get("api_text") or read_page(row["url"])
    except Exception as e:print("Quelle nicht lesbar:",type(e).__name__,flush=True);return ""
def relevant(page,q):
    words={w for w in re.findall(r"\w{2,}",norm(q)) if w not in "wie was ist der die das hat und bitte welche viel wer ein eine nach".split()}
    pieces=[page[i:i+580] for i in range(0,len(page),420)]
    def score(p):
        t=norm(p)
        return sum(2 if w.isdigit() or any(c.isdigit() for c in w) else 1 for w in words if w in t)
    return max(pieces,key=score,default="") if pieces else ""
def trim_excerpt(text,q,limit):
    if len(text)<=limit:return text
    # Prefer excerpts matching model numbers, question words and actual specifications.
    words={w for w in re.findall(r"\w{2,}",norm(q)) if w not in "wie was ist der die das hat und bitte welche viel wer ein eine nach".split()}
    chunks=[text[i:i+limit] for i in range(0,len(text),max(40,limit//2))]
    def score(p):
        t=norm(p)
        return sum(3 if any(c.isdigit() for c in w) else 1 for w in words if w in t)+0.4*min(4,len(re.findall(r"\d+\s*(?:PS|kW|Nm|km/h|kg|GB|hp)\b",p,re.I)))
    return max(chunks,key=lambda p:(score(p),len(p)),default=text[:limit])
def research(q,lang,thorough=None):
    if thorough is None:thorough=bool(re.search(r"\b(?:ausfuhrlich|grundlich|detailliert|detayli|ayrintili)\b",norm(q)))
    topic=topic_for(q)
    topic=re.sub(r"\b(?:ausführlich|gründlich|detailliert|detaylı|ayrıntılı)\b","",topic,flags=re.I).strip()
    started=time.monotonic()
    print("Recherche:","(gründlich)" if thorough else "(schnell)",flush=True)
    rows=search(topic,lang,thorough=thorough)
    print("Suchzeit:",round(time.monotonic()-started,1),"s",flush=True)
    used_english=False
    def add_english():
        nonlocal used_english,rows
        if used_english:return False
        used_english=True
        try:
            translated=english_query(topic)
            print("Weitere Suche auf Englisch",flush=True)
            fresh=search(translated,"en",thorough=thorough)
            if fresh:
                rows=(fresh+[r for r in rows if r["url"] not in {f["url"] for f in fresh}])[:4]
                return True
        except Exception as e:print("Suchphrase:",type(e).__name__,str(e),flush=True)
        return False
    if len(rows)<2:add_english()
    if not rows:return dict(answer="Keine erreichbaren Suchergebnisse gefunden." if lang=="de" else "Arama sonuçlarına erişemedim.",sources=[],source="https://www.google.com/search?"+urlencode({"q":topic}))
    def collect():
        tick=time.monotonic()
        with ThreadPoolExecutor(max_workers=4) as pool:pages=list(pool.map(safe,rows))
        ev=[dict(id=i,title=r["title"][:100],snippet=r["snippet"][:750],page=relevant(p,topic)) for i,(r,p) in enumerate(zip(rows,pages),1)]
        print("Quellenzeit:",round(time.monotonic()-tick,1),"s",flush=True)
        return pages,ev
    def compact(ev):
        if thorough:return ev
        specs=bool(re.search(r"\b(?:datenblatt|leistungsdatenblatt|technische daten|teknik veri)\b",norm(topic)))
        # Keep all result titles and snippets; add only useful page text, not repeated navigation or boilerplate.
        return [dict(id=e["id"],title=e["title"],snippet=trim_excerpt(e["snippet"],topic,550 if specs else 340),
                     page=trim_excerpt(e["page"],topic,330 if specs else 220) if e["page"] and norm(e["page"]) not in norm(e["snippet"]) else "") for e in ev]
    pages,evidence=collect()
    try:
        answer=reply(topic,lang,evidence=compact(evidence),thorough=thorough)
        if thorough and not used_english and re.search(r"nicht (?:eindeutig|angegeben|genannt|ersichtlich)|keine (?:Angabe|Information)|belirtilmemi[şs]|yetersiz|bulunamad[ıi]",answer,re.I) and add_english():
            pages,evidence=collect()
            answer=reply(topic,lang,evidence=compact(evidence),thorough=thorough)
    except Exception as e:
        print("Zusammenfassung:",type(e).__name__,str(e),flush=True)
        answer=extractive_fallback(topic,lang,evidence)

    print("Recherche gesamt:",round(time.monotonic()-started,1),"s",flush=True)
    return dict(answer=answer,sources=[dict(r,read=bool(p),excerpt=e["page"] or e["snippet"]) for r,p,e in zip(rows,pages,evidence)],read_count=sum(bool(p) for p in pages))

def extractive_fallback(topic,lang,evidence):
    # For specification questions, quote measured values from the actual source
    # excerpts, preserving the source index and without merging variants.
    terms={w for w in re.findall(r"\w{2,}",norm(topic)) if any(c.isdigit() for c in w)}
    units=r"(?:PS|kW|hp|bhp|Nm|km/h|kg|GB|GiB|MB|MHz|GHz|Watt|kWh|MPa|bar|cm³|ccm|cc|°C|Liter|litre|liters?|l/100\s*km|mm|ms|Volt)"
    values=[]
    for e in evidence:
        content=e["title"]+" "+e["snippet"]+" "+e["page"]
        # A specific product/model query must match the source, to avoid
        # presenting unrelated numbers.
        if terms and not all(w in norm(content) for w in terms):continue
        for match in re.finditer(r"(?<!\w)\d+(?:[.,]\d+)?\s*"+units+r"\b",content,re.I):
            value=" ".join(match[0].split())
            if value.casefold() not in {v.casefold() for v,_ in values}:
                values.append((value,e["id"]))
    prefix="In den gefundenen Quellen stehen folgende Angaben:" if lang=="de" else "Bulunan kaynaklarda şu değerler yer alıyor:"
    end="Die Werte können zu unterschiedlichen Varianten gehören. Die Quellen stehen unten." if lang=="de" else "Değerler farklı varyantlara ait olabilir. Kaynaklar aşağıda."
    if values:
        return prefix+" "+", ".join(f"{v} [{i}]" for v,i in values[:6])+". "+end
    return "Ich habe Quellen gefunden. Eine zuverlässige Zusammenfassung ist gerade nicht möglich. Die relevanten Auszüge stehen unten." if lang=="de" else "Kaynakları buldum. Güvenilir bir özet hazırlayamadım. İlgili alıntılar aşağıda."
