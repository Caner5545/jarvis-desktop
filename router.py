"""Routes explicit Windows commands separately from research and chat."""
import re,threading,time
from concurrent.futures import ThreadPoolExecutor
from brain import language,norm,reply
from research import research,topic_for

class Router:
    def __init__(self,local,memory,corrections):
        self.local=local; self.memory=memory;self.corrections=corrections; self.history=[]; self.last_sources=[]; self.last_topic=""; self.last_lang="de";self.lock=threading.Lock()
    def one(self,q,lang):
        x=norm(q)
        tr=lang=="tr"
        local=bool(re.match(r"^(?:offne|oeffne|starte|schliesse|beende|notiz|merke dir|not al|timer|programme|pc.status|systemstatus|was weisst du|vergiss|korrigiere|duzelt|hatirla|benim hakkimda|notlarim|meine notizen|wer ist dein erschaffer|wer hat dich|seni kim|wie spat|wie viel uhr|wieviel uhr|welcher tag|welches datum|saat kac|bugun gunlerden)\b",x) or re.search(r"\b(?:ac|baslat|acar misin|kapat|offnen|starten)\s*[.!?]*$",x))
        monitor=bool(re.search(r"\b(?:pc|computer|rechner|system|cpu|gpu|ram|prozessor|grafikkarte|bilgisayar\w*|islemci\w*|bellek)\b",x) and re.search(r"\b(?:status|auslastung|temperatur\w*|langsam|ramtop|laufzeit|durum\w*|kullan\w*|am meisten|beansprucht|ausgelastet|verbraucht|last|wie geht es meinem|ne durumda)\b",x)) or x.strip(" ?.") in ("cpu","ram","gpu","pc-status","systemstatus")
        explicit=bool(re.match(r"^(?:recherchiere|finde heraus|google|suche|arastir|internette ara)\b",x))
        if self.local.weather(q) and not explicit:local=True
        if local or (monitor and not explicit):
            r=self.local.command(q,lang)
            if r:return r
        key=x.strip(" .?!,")
        if key in ("neues gesprach","gesprach zurucksetzen","neues thema","yeni sohbet","sohbeti sifirla"):
            self.history.clear();self.last_topic="";self.last_sources=[]
            return {"answer":"Yeni bir sohbet başlatalım." if tr else "Alles klar, wir fangen neu an.","reset":True}
        if re.fullmatch(r"(?:was kannst du(?: denn)?(?: so)?(?: alles)?(?: machen| tun)?|was sind deine funktionen|wie kannst du mir helfen|ne(?:ler)? yapabilirsin|bana nasil yardim edebilirsin)",key):
            return {"answer":("Seninle sohbet edebilirim, internette araştırma yapabilirim, hava durumuna ve bilgisayarının durumuna bakabilirim. Ayrıca program açabilir, not alabilir ve zamanlayıcı kurabilirim." if tr else "Ich kann mit dir auf Deutsch und Türkisch reden, im Netz recherchieren und Wetter oder PC-Auslastung prüfen. Ich kann auch Programme öffnen, Notizen speichern und Timer stellen.")}
        if re.fullmatch(r"(?:woher weisst du (?:das|es)(?: denn)?|woher hast du das|was ist deine quelle|quellen?|(?:bunu )?nereden biliyorsun|kaynagin ne)",key):
            if self.last_sources:
                return {"answer":"Son yanıtımda bu arama sonuçlarını kullandım." if tr else "Für meine letzte Antwort habe ich diese Suchergebnisse verwendet.", "sources":list(self.last_sources)}
            if not self.history:
                return {"answer":"Hangi bilgiyi kastediyorsun?" if tr else "Welche Aussage meinst du genau?"}
            if re.match(r"^(?:was kannst du|ne(?:ler)? yapabilirsin)",norm(self.history[-2]["content"])):
                return {"answer":"Bunlar bilgisayarında etkin olan özelliklerim." if tr else "Das sind die Funktionen, die bei mir auf deinem PC eingerichtet sind."}
            # Quote actual user wording only if it overlaps the answer in a distinctive term.
            last=self.history[-1]["content"]
            excluded=set("deine deinem deinen deiner dieses diese wurde einen einem konnte mochte immer nicht gerne schon warum gerne eigentlich antwort frage kannst weisst woher wurde machen deine etwas genannt daha benim senin bunu nasil hangi acaba neden benim istiyorum vermek istedigin istedigini hangi soylemek bilmek haben meine meinen finde findest nennen".split())
            def terms(line):
                return set(re.findall(r"\b[\w-]{5,}\b",norm(line)))-excluded
            for turn in reversed(self.history[::2]):
                line=turn["content"]
                if len(line)>280 or re.search(r"\b(?:passwort|sifrem|iban|api.key|telefonnummer|adresse)\b",norm(line)):continue
                if terms(line)&terms(last) and re.search(r"\b(?:ich|wir|mein\w*|ben|benim|istiyorum|seviyorum)\b",norm(line)):
                    return {"answer":("Konuşmamızda şöyle demiştin: “"+line+"”" if tr else "Im Gespräch hast du gesagt: „"+line+"“")}
            return {"answer":"Son yanıtım için internette arama yapmadım. Kesin bir kaynak gösteremiyorum." if tr else "Für meine letzte Antwort habe ich keine Websuche gemacht. Einen genauen Beleg kann ich dafür gerade nicht nennen."}
        private=bool(re.search(r"\b(?:passwort|sifrem|meine adresse|meine telefonnummer|iban|api.key|meine email|telefon numaram)\b",x))
        own=bool(re.search(r"\b(?:mein(?:e|en|em|er|es)?|benim|arabam\w*)\b",x))
        follow=bool(re.match(r"^(?:und\b|peki\b|ist (?:er|sie|das)\b|bunun\b|wie (?:teuer|zuverlassig) ist (?:er|sie|das)\b)",x))
        chat=bool(re.search(r"\b(?:ich|mich|mir|wir|du|dir|dich|dein\w*|findest du|deiner meinung|erklar\w*|einfacher|nochmal|genauer|kurzer|ubersetz\w*|schreib\w*|erzahl\w*|warum eigentlich|ben|sen|bana|sence|anlat\w*|acikla\w*|cevir\w*|yaz|kisa\w*)\b",x))
        current=bool(re.search(r"\b(?:aktuell\w*|heute|gestern|morgen|neueste\w*|nachrichten|preis\w*|kostet|offnungszeiten|guncel\w*|bugun|yarin|haberler|fiyat\w*|ne kadar)\b",x))
        factual=bool(re.match(r"^(?:wer (?:ist|war)|wann (?:ist|war|wurde)|wie (?:viel\w*|hoch|weit|gross|schnell|lang|alt)|wieviel\w*|welche\w* (?:motor|leistung)|wo liegt|was (?:ist|sind) (?:die|der|das) (?:hauptstadt|einwohnerzahl)|kac|kimdir)\b",x) or re.search(r"\b(?:datenblatt|leistungsdatenblatt|technische daten|baujahr|beygir|kac gezegen|kac tane|teknik ozellik\w*|w\s*\d{3}|m\s*\d{3}|e\s*500)\b",x))
        follow_fact=follow and self.last_topic and bool(re.search(r"\b(?:schwachstellen|verbrauch|drehmoment|leistung|motor\w*|ps|zuverlassig|teuer|fiyat\w*|yakit\w*|beygir)\b",x))
        if not private and (explicit or (current and not re.search(r"\b(?:ich|mich|mein\w*|ben|benim|mir geht|wie geht|wie war dein|erzahl|schreib|guten morgen)\b",x)) or (not own and not chat and (factual or follow_fact))):
            topic=topic_for(q)
            if self.last_topic and re.match(r"^(?:und\b|peki\b|ist (?:er|sie|das)\b|bunun\b|wie (?:teuer|zuverlassig) ist (?:er|sie|das)\b)",x) and not re.search(r"\b[wb]\s*\d{3}\b",x):
                topic=self.last_topic+" "+topic
            result=research(topic,lang,thorough=bool(re.search(r'\b(?:ausfuhrlich|grundlich|detailliert|detayli|ayrintili)\b',x)))
            if result.get("sources"):self.last_topic=topic[:240]
            return result
        try:
            a=reply(q,lang,history=self.history,memory=str(self.memory()),thorough=bool(re.search(r"\b(?:ausfuhrlich|detailliert|detayli|ayrintili)\b",x)))
        except Exception as e:
            print("Gespräch:",type(e).__name__,str(e),flush=True)
            a="Ich habe gerade keine zuverlässige Antwort. Frag mich bitte noch einmal." if not tr else "Şu anda güvenilir bir yanıt veremiyorum. Lütfen tekrar sor."
        return {"answer":a}
    def ask(self,q,hint=""):
        q=re.sub(r"^(?:hey\s+)?jarvis[\s,.:!]+","",q.strip(),flags=re.I)[:2000]
        with self.lock:
            for a,b in self.corrections():q=re.sub(r"(?<!\w)"+re.escape(a)+r"(?!\w)",lambda _:b,q,flags=re.I)
            lang=language(q,hint,self.last_lang);self.last_lang=lang
            # Explicit separators before an independent command. Keep "Steam und Discord" together.
            parts=re.split(r"(?:\s+(?:und dann|und|danach|ve sonra|ve)\s+|,\s*)(?=(?:öffne|starte|recherchiere|suche|prüfe|gib mir|araştır)\b)|[;]\s*",q,flags=re.I)
            parts=[p.strip() for p in parts if p.strip()][:4]
            if len(parts)>1:
                # Only launch safe explicitly named programs immediately; other tasks retain their confirmation UI.
                fast=[];slow=[]
                for p in parts:
                    if re.match(r"^(?:öffne|starte)\b",p,re.I):fast.append(p)
                    else:slow.append(p)
                results=[]
                with ThreadPoolExecutor(max_workers=2) as pool:
                    f=pool.submit(lambda:[self.one(p,lang) for p in fast])
                    results=[self.one(p,lang) for p in slow]+f.result()
                sources=[]; answers=[]
                for item in results:
                    offset=len(sources)
                    if item.get("answer"):
                        answers.append(re.sub(r"\[(\d+)\]",lambda m:"["+str(int(m[1])+offset)+"]",item["answer"]))
                    sources.extend(item.get("sources",[]))
                answer=" ".join(answers)
                pending=[r for r in results if r.get("action","none")!="none"]
                if pending:answer+=(" Weitere bestätigungspflichtige Aufgaben bitte einzeln stellen." if lang=="de" else " Onay gerektiren diğer görevleri ayrı iste.")
                r=dict(answer=answer,sources=sources)
            else:r=self.one(q,lang)
            r=dict(query=q,lang=lang,answer="",action="none",value="",**{})|r
            if r.pop("reset",False):return r
            self.last_sources=list(r.get("sources") or [])
            if not self.last_sources:self.last_topic=""
            if r["answer"]:self.history.extend([dict(role="user",content=q),dict(role="assistant",content=r["answer"])]);self.history=self.history[-12:]
            return r
