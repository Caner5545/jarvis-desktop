from unittest import TestCase
from unittest.mock import patch, Mock
from types import SimpleNamespace


class Sprachtest(TestCase):
    def setUp(self):
        import lokal
        self.j=lokal
        self.model=Mock()
        self.rec=self.enterContext(patch.object(lokal,"recognizer",return_value=self.model))
        self.enterContext(patch.object(lokal,"active_model","auto"))
        self.available=self.enterContext(patch.object(lokal,"installed",side_effect=lambda n:n!="turbo"))
        self.raw=b"\x00\x09"*16000

    def segment(self,text="Saat kaç?",score=-.2,lang="tr",prob=.9):
        return ([SimpleNamespace(text=text,avg_logprob=score,no_speech_prob=.04)],
                SimpleNamespace(language=lang,language_probability=prob))

    def test_sprache_und_laenge(self):
        self.model.transcribe.return_value=self.segment()
        short=self.j.timed_speech(self.raw,True,"auto")
        self.assertEqual((short["lang"],short["model"]),("tr","small"))
        self.assertIsNone(self.model.transcribe.call_args.kwargs["language"])
        self.assertEqual(self.j.timed_speech(self.raw*6,True,"de")["model"],"medium")
        self.assertEqual(self.model.transcribe.call_args.kwargs["language"],"de")

    def test_zweiter_versuch(self):
        self.model.transcribe.side_effect=[self.segment(score=-1.2),self.segment()]
        result=self.j.timed_speech(self.raw,True,"auto")
        self.assertEqual([r["model"] for r in result["results"]],["small","medium"])
        self.assertEqual(result["model"],"medium")
        self.assertFalse(result["uncertain"])

    def test_unsicher_bleibt_gesperrt(self):
        self.model.transcribe.return_value=self.segment(prob=.1)
        self.assertTrue(self.j.timed_speech(self.raw,True,"auto")["uncertain"])

    def test_keine_zusatzmodelle(self):
        self.available.side_effect=lambda n:n=="small"
        self.assertEqual(self.j.model_order(10,False),["small"])
        self.assertTrue(self.j.timed_speech(bytes(32000),True,"auto")["uncertain"])
        self.rec.assert_not_called()

    def test_turbo_und_manuell(self):
        self.available.side_effect=lambda n:True
        self.assertEqual(self.j.model_order(7,False),["turbo","medium"])
        with patch.object(self.j,"active_model","medium"):
            self.assertEqual(self.j.model_order(1,False),["medium"])

    def test_stopp_nur_mit_name(self):
        for text in ("Jarvis, Stopp!", "Jarvis dur.", "Hey Jarvis stop"):
            self.assertTrue(self.j.is_stop(text),text)
        for text in ("Stopp","Dur","warte","Jarvis","Sag Jarvis Stopp","Jarvis stopp die Zeit"):
            self.assertFalse(self.j.is_stop(text),text)

    def test_unsicherer_stopp(self):
        self.model.transcribe.side_effect=[self.segment("Jarvis dur",-.9),self.segment("Jarvis dur")]
        self.assertFalse(self.j.interrupt(self.raw)["stop"])
        self.assertTrue(self.j.interrupt(self.raw)["stop"])
