import router,brain,research,unittest
from unittest.mock import patch
class Local:
    @staticmethod
    def weather(q):return 'wetter' in q.lower()
    @staticmethod
    def command(q,lang):return {'answer':'LOCAL '+q}
class Test(unittest.TestCase):
    def setUp(self):self.r=router.Router(Local(),lambda:[],lambda:[])
    @patch('router.research')
    def test_general(self,r):
        r.return_value={'answer':'388 oder 408 PS [1]','sources':[{'title':'test'}]}
        d=self.r.ask('Wie viel PS hat E500 W212?','de')
        self.assertIn('W212',r.call_args.args[0]);self.assertNotIn('W211',r.call_args.args[0]);self.assertEqual(d['lang'],'de')
        self.r.ask('Und was sind seine Schwachstellen?','de')
        self.assertIn('W212',r.call_args.args[0])
    @patch('router.research')
    def test_turkish(self,r):
        r.return_value={'answer':'8 gezegen [1]','sources':[{'title':'test'}]}
        self.assertEqual(self.r.ask('Güneş sisteminde kaç gezegen var?')['lang'],'tr')
    @patch('router.research')
    def test_multi(self,r):
        r.return_value={'answer':'Fakten [1]','sources':[{'title':'test'}]}
        result=self.r.ask('Öffne Steam und Discord, recherchiere Mercedes W212','de')
        self.assertIn('LOCAL Öffne Steam und Discord',result['answer']);self.assertIn('Fakten',result['answer'])
    def test_source_reference_optional(self):
        e=[dict(id=1,title='W211 E500',snippet='306 PS',page='')]
        self.assertEqual(brain.validate_evidence_answer('306 PS.', 'W211 E500', e),'306 PS.')
        self.assertEqual(brain.validate_evidence_answer('306 PS (Quelle 1).','W211 E500',e),'306 PS [1].')
        with self.assertRaises(ValueError):brain.validate_evidence_answer('999 PS.', 'W211 E500',e)
    def test_final(self):
        self.assertEqual(brain.final('<think>English thought</think>Es sind acht Planeten.','de'),'Es sind acht Planeten.')
        with self.assertRaises(ValueError):brain.final('<think>unfinished','de')
        with self.assertRaises(ValueError):brain.final('The engine is the motor and it has power.','de')
        self.assertEqual(research.topic_for('Recherchiere Mercedes B212 E500'),'Mercedes W212 E500')
    @patch('research.english_query',side_effect=ValueError())
    @patch('research.search',return_value=[dict(title='Test',url='https://example.com',snippet='388 PS')])
    @patch('research.safe',return_value='')
    @patch('research.reply',side_effect=ValueError())
    def test_fallback(self,*m):
        ans=research.research('PS?','de');self.assertIn('388 PS',ans['answer']);self.assertEqual(ans['sources'][0]['excerpt'],'388 PS')
    @patch('research.english_query',return_value='Test topic')
    @patch('research.search',return_value=[
        dict(title='One',url='https://example.com/1',snippet='306 PS'),
        dict(title='Two',url='https://example.com/2',snippet='388 PS')])
    @patch('research.safe',return_value='')
    @patch('research.reply',return_value='Nicht eindeutig angegeben.')
    def test_quick_no_extra_model(self,answer,page,search,translation):
        research.research('E500?','de')
        self.assertEqual(answer.call_count,1)
        translation.assert_not_called()
        self.assertFalse(answer.call_args.kwargs['thorough'])
        answer.reset_mock()
        research.research('Recherchiere ausführlich E500?','de')
        self.assertEqual(answer.call_count,2)
        translation.assert_called_once()
        self.assertTrue(answer.call_args.kwargs['thorough'])
    @patch("router.research",side_effect=AssertionError("unexpected web"))
    @patch("router.reply",return_value="Im Gespräch.")
    def test_chat(self,reply,web):
        self.assertIn("Programme",self.r.ask("Was kannst du alles machen?")["answer"])
        self.assertIn("Funktionen",self.r.ask("Woher weißt du das?")["answer"])
        self.r.ask("Ich möchte meinen PC Morgenstern nennen. Wie findest du den Namen?")
        self.assertTrue(reply.called)
        self.assertEqual(self.r.ask("Peki ona hangi adı vermek istiyorum?")["lang"],"tr")
        self.assertEqual(self.r.ask("Woher weißt du das?")["lang"],"de")
        self.r.ask("Erklär mir das einfacher?")
        self.r.ask("Was denkst du darüber?")
        self.assertEqual(len(self.r.history),12)
        self.r.ask("Neues Gespräch")
        self.assertEqual(self.r.history,[])
        web.assert_not_called()
    @patch("router.research")
    def test_source_followup(self,web):
        web.return_value={"answer":"Antwort","sources":[{"title":"Test","url":"https://example.com"}]}
        self.r.ask("Recherchiere den M113")
        self.assertEqual(self.r.ask("Woher weißt du das?")["sources"][0]["title"],"Test")
        web.assert_called_once()
    @patch("router.research")
    @patch("router.reply",return_value="Antwort")
    def test_modes(self,reply,web):
        web.return_value={"answer":"Web","sources":[]}
        self.assertEqual(self.r.ask("Was kostet ein E500 aktuell?")["answer"],"Web")
        self.assertEqual(self.r.ask("Wie geht es dir heute?")["answer"],"Antwort")
        self.assertIn("LOCAL",self.r.ask("Wie ist mein PC-Status?")["answer"])
        self.assertEqual(self.r.ask("Was meinst du zum M113?")["answer"],"Antwort")
        web.assert_called_once()
    def test_exact_quote(self):
        line="Ich möchte meinen PC Morgenstern nennen. Wie findest du den Namen?"
        self.r.history=[dict(role="user",content=line),dict(role="assistant",content="Klingt gut."),dict(role="user",content="Peki ona hangi adı vermek istiyorum?"),dict(role="assistant",content="PC'ne Morgenstern adını vermek istediğini biliyorum.")]
        self.assertIn(line,self.r.ask("Woher weißt du das?")["answer"])
if __name__=='__main__':unittest.main()
