import tempfile
import unittest
from pathlib import Path

from vagas15.models import Job
from vagas15.notify import montar_mensagem
from vagas15.update import detectar_novas


def _job(title="Jovem Aprendiz", company="Panvel", city="Ponta Grossa"):
    return Job(source="gupy", title=title, company=company, city=city, state="PR")


class DetectarNovasTest(unittest.TestCase):
    def test_sem_arquivo_anterior_e_linha_de_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            uids, novas = detectar_novas(tmp, [_job()])
            self.assertEqual(novas, [])
            self.assertEqual(uids, set())

    def test_vaga_que_nao_estava_e_nova(self):
        import json

        with tempfile.TemporaryDirectory() as tmp:
            antiga = _job()
            (Path(tmp) / "vagas.json").write_text(
                json.dumps({"vagas": [{
                    "source": antiga.source, "title": antiga.title,
                    "company": antiga.company, "city": antiga.city,
                    "state": antiga.state, "url": "https://exemplo.com/1",
                }]}),
                encoding="utf-8",
            )
            nova = _job(title="Jovem Aprendiz Administrativo", company="Catho")
            uids, novas = detectar_novas(tmp, [antiga, nova])
            self.assertEqual([j.title for j in novas], ["Jovem Aprendiz Administrativo"])
            self.assertIn(nova.uid, uids)
            self.assertNotIn(antiga.uid, uids)


class MensagemWhatsAppTest(unittest.TestCase):
    def test_monta_mensagem_com_link(self):
        job = _job()
        job.url = "https://exemplo.com/vaga"
        msg = montar_mensagem([job])
        self.assertIn("vaga(s) nova(s)", msg)
        self.assertIn("https://exemplo.com/vaga", msg)


if __name__ == "__main__":
    unittest.main()
