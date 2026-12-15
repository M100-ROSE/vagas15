import unittest

from vagas15.filters import DEFAULT_KEYWORDS, Config, eligible, is_apprentice, location_ok, parse_age_min
from vagas15.models import Job


class AgeFilterTest(unittest.TestCase):
    def test_ranges(self):
        self.assertEqual(parse_age_min("Programa para 14 a 24 anos"), 14)
        self.assertEqual(parse_age_min("entre 16 e 22 anos"), 16)
        self.assertEqual(parse_age_min("18 a 22 anos"), 18)

    def test_minimums(self):
        self.assertEqual(parse_age_min("É necessário ter 16 anos"), 16)
        self.assertEqual(parse_age_min("a partir de 18 anos"), 18)
        self.assertEqual(parse_age_min("maiores de 18 anos"), 18)
        self.assertEqual(parse_age_min("idade mínima: 17"), 17)
        self.assertEqual(parse_age_min("18+"), 18)

    def test_company_time_is_not_age(self):
        self.assertIsNone(parse_age_min("Empresa com 20 anos de mercado"))
        self.assertIsNone(parse_age_min("Com 15 anos de tradição"))
        self.assertEqual(parse_age_min("Com 18 anos de idade"), 18)

    def test_no_limit(self):
        self.assertEqual(parse_age_min("Sem limite de idade"), 14)


class ApprenticeTest(unittest.TestCase):
    def test_keywords(self):
        self.assertTrue(is_apprentice("Jovem Aprendiz Administrativo"))
        self.assertTrue(is_apprentice("Programa de Aprendizagem"))
        self.assertTrue(is_apprentice("Menor Aprendiz"))
        self.assertFalse(is_apprentice("Aprendizado de máquina"))
        self.assertFalse(is_apprentice("Estágio em Engenharia"))

    def test_primeiro_emprego_alone_is_not_apprentice(self):
        cfg = Config(city="Ponta Grossa", uf="PR")
        job = Job(source="teste", title="Primeiro Emprego", city="Ponta Grossa", state="PR")
        self.assertFalse(eligible(job, cfg))

    def test_default_keywords(self):
        self.assertEqual(
            DEFAULT_KEYWORDS,
            [
                "Jovem Aprendiz",
                "Aprendiz Administrativo",
                "Aprendiz de Comércio",
                "Aprendiz Industrial",
                "Adolescente Aprendiz",
                "Primeiro Emprego",
            ],
        )
        self.assertEqual(Config().keywords, DEFAULT_KEYWORDS)


class LocationTest(unittest.TestCase):
    def setUp(self):
        self.cfg = Config(city="Ponta Grossa", uf="PR")

    def test_ponta_grossa(self):
        job = Job(source="teste", title="Jovem Aprendiz", city="Ponta Grossa", state="PR")
        self.assertTrue(location_ok(job, self.cfg))

    def test_other_city_without_nearby(self):
        job = Job(source="teste", title="Jovem Aprendiz", city="Curitiba", state="PR")
        self.assertFalse(location_ok(job, self.cfg))

    def test_nearby(self):
        cfg = Config(city="Ponta Grossa", uf="PR", nearby=True)
        job = Job(source="teste", title="Jovem Aprendiz", city="Castro", state="PR")
        self.assertTrue(location_ok(job, cfg))

    def test_remote(self):
        job = Job(source="teste", title="Jovem Aprendiz", remote=True)
        self.assertTrue(location_ok(job, self.cfg))

    def test_remote_disabled(self):
        cfg = Config(city="Ponta Grossa", uf="PR", include_remote=False)
        job = Job(source="teste", title="Jovem Aprendiz", remote=True)
        self.assertFalse(location_ok(job, cfg))


if __name__ == "__main__":
    unittest.main()
