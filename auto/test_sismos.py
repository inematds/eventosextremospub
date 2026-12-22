import argparse
from datetime import datetime
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError
import sismos


def evento(eid='usnovo', mag=7, idade=60, **kw):
    return {'id': eid, 'properties': dict(time=(10000-idade)*1000, mag=mag, **kw)}


class Rede(unittest.TestCase):
    """Uma queda de rede não derruba a rodada (22/12/2026)."""
    def obter(self, *respostas):
        self.esperas = []
        with patch('sismos.urlopen', side_effect=respostas), patch('sismos.time.sleep', self.esperas.append):
            return sismos.obter('all_day')

    def test_tenta_de_novo(self):
        bom = io.BytesIO(b'{"features": []}')
        self.assertEqual(self.obter(URLError('sem rede'), io.BytesIO(b'{"features": '), bom), {'features': []})
        self.assertEqual(self.esperas, [5, 20])

    def test_tres_falhas_sobem(self):
        with self.assertRaises(URLError):
            self.obter(*[URLError('sem rede')] * 3)
        with self.assertRaises(ValueError):
            self.obter(*[io.BytesIO(b'{"outra": 1}') for _ in range(3)])


class SismosTest(unittest.TestCase):
    def test_horarios(self):
        for entrada, esperado in [('2026-12-01 03:59','2026-12-01 06:15'),
                                   ('2026-12-01 06:00','2026-12-01 06:15'),
                                   ('2026-12-01 06:16','2026-12-01 07:15'),
                                   ('2026-12-01 21:16','2026-12-02 06:15'),
                                   ('2026-12-31 23:59','2027-01-01 06:15')]:
            with self.subTest(entrada=entrada):
                self.assertEqual(sismos.quando(datetime.fromisoformat(entrada).replace(tzinfo=sismos.TZ)), esperado)

    def test_magnitude_baixa_e_antigos_nao_disparam(self):
        dados={'features':[evento(mag=5), evento('antigo',idade=8000), evento('futuro',idade=-30)]}
        self.assertEqual(sismos.candidatos(dados,{},10000),[])

    def test_novo_e_nao_repetido(self):
        e=evento()
        self.assertEqual(sismos.candidatos({'features':[e]}, {},10000),[e])
        self.assertEqual(sismos.candidatos({'features':[e]}, {'usnovo':1},10000),[])

    def test_alertas_e_escalada(self):
        e=evento(mag=5,tsunami=1)
        self.assertEqual(sismos.candidatos({'features':[e]}, {'usnovo':1},10000),[e])
        self.assertEqual(sismos.nivel(evento(mag=5,alert='orange')),2)
        self.assertEqual(sismos.nivel(evento(mag=5,alert='green')),0)

    def test_vigia_inicializa_sem_gerar(self):
        with tempfile.TemporaryDirectory() as td:
            estado=Path(td)/'estado.json'
            args=argparse.Namespace(estado=str(estado),fixture=None,dry_run=False)
            with patch.object(sismos,'obter',return_value={'features':[evento()]}), patch.object(sismos.subprocess,'run') as run:
                sismos.vigiar(args)
                run.assert_not_called()
            self.assertEqual(json.loads(estado.read_text())['vistos'],{'usnovo':1})

    def test_vigia_dispara_uma_vez_so_depois_da_fila(self):
        with tempfile.TemporaryDirectory() as td:
            estado=Path(td)/'estado.json'
            sismos.salvar(estado,{'vistos':{},'tentativas':{}})
            args=argparse.Namespace(estado=str(estado),fixture=None,dry_run=False)
            with patch.object(sismos,'RAIZ',Path(td)), patch.object(sismos,'obter',return_value={'features':[evento()]}), patch.object(sismos.time,'time',return_value=10000), patch.object(sismos,'enfileirado',side_effect=[None,(123,)]), patch.object(sismos.subprocess,'run') as run:
                sismos.vigiar(args)
                self.assertEqual(run.call_count,1)
                self.assertEqual(run.call_args.args[0][-1],'sismo-alerta')
            self.assertEqual(json.loads(estado.read_text())['vistos']['usnovo'],1)

    def test_falha_nao_consume_alerta(self):
        with tempfile.TemporaryDirectory() as td:
            estado=Path(td)/'estado.json'
            sismos.salvar(estado,{'vistos':{},'tentativas':{}})
            args=argparse.Namespace(estado=str(estado),fixture=None,dry_run=False)
            with patch.object(sismos,'RAIZ',Path(td)), patch.object(sismos,'obter',return_value={'features':[evento()]}), patch.object(sismos.time,'time',return_value=10000), patch.object(sismos,'enfileirado',return_value=None), patch.object(sismos.subprocess,'run') as run:
                sismos.vigiar(args)
                sismos.vigiar(args)
                self.assertEqual(run.call_count,1)  # cooldown, sem duplicar imediatamente
            self.assertEqual(json.loads(estado.read_text())['vistos'],{})

    def test_dry_run_nao_dispara_nem_consume(self):
        with tempfile.TemporaryDirectory() as td:
            estado=Path(td)/'estado.json'
            sismos.salvar(estado,{'vistos':{},'tentativas':{}})
            antes=estado.read_bytes()
            args=argparse.Namespace(estado=str(estado),fixture=None,dry_run=True)
            with patch.object(sismos,'obter',return_value={'features':[evento()]}), patch.object(sismos.time,'time',return_value=10000), patch.object(sismos.subprocess,'run') as run:
                sismos.vigiar(args)
                run.assert_not_called()
            self.assertEqual(antes,estado.read_bytes())

    def test_um_terremoto_por_dia_alerta_nao_sai_se_diario_ja_comecou(self):
        with tempfile.TemporaryDirectory() as td:
            estado=Path(td)/'estado.json'
            sismos.salvar(estado,{'vistos':{},'tentativas':{}})
            dia=datetime.now(sismos.TZ).strftime('%Y-%m-%d')
            (Path(td)/f'edicoes/{dia}-terremotos').mkdir(parents=True)
            args=argparse.Namespace(estado=str(estado),fixture=None,dry_run=False)
            with patch.object(sismos,'RAIZ',Path(td)), patch.object(sismos,'obter',return_value={'features':[evento()]}), patch.object(sismos.time,'time',return_value=10000), patch.object(sismos,'enfileirado',return_value=None), patch.object(sismos.subprocess,'run') as run:
                sismos.vigiar(args)
                run.assert_not_called()
            self.assertEqual(json.loads(estado.read_text())['vistos'],{'usnovo':1})  # não volta amanhã como alerta

    def test_um_terremoto_por_dia_segundo_alerta_e_diario(self):
        with tempfile.TemporaryDirectory() as td:
            dia='2026-12-08'
            for nome in (f'{dia}-terremotos-alerta-a-n1', f'{dia}-terremotos-alerta-b-n1'):
                (Path(td)/'edicoes'/nome).mkdir(parents=True)
            fila=lambda origem: (1,) if origem.endswith('alerta-a-n1') else None
            with patch.object(sismos,'RAIZ',Path(td)), patch.object(sismos,'enfileirado',side_effect=fila):
                self.assertEqual(sismos.terremoto_do_dia(dia, exceto=f'{dia}-terremotos'), f'{dia}-terremotos-alerta-a-n1')  # diário pula
                self.assertEqual(sismos.terremoto_do_dia(dia, exceto=Path(td)/f'edicoes/{dia}-terremotos-alerta-b-n1'), f'{dia}-terremotos-alerta-a-n1')
                self.assertIsNone(sismos.terremoto_do_dia(dia, exceto=Path(td)/f'edicoes/{dia}-terremotos-alerta-a-n1'))  # retomada do próprio alerta

    def test_pauta_sem_novidade_ou_fraco_nao_sai(self):
        # Nei, 09/12/2026: repetido ou fraco não publica no dia
        with tempfile.TemporaryDirectory() as td:
            b=Path(td)
            feats=[evento('velho',mag=6.4,idade=5000), evento('fraco',mag=5.6,idade=60),
                   evento('flag',mag=3.9,idade=60,tsunami=1), evento('alerta',mag=6.8,idade=60)]
            (b/'usgs_4.5_week.geojson').write_text(json.dumps({'features':feats}))
            ids=lambda r:[e['id'] for e in r]
            self.assertEqual(ids(sismos.pauta(b, desde=9000)), ['alerta'])          # velho antes da janela, fraco e flag não contam
            self.assertEqual(ids(sismos.pauta(b, desde=9000, ja_cobertos={'alerta'})), [])  # já saiu como alerta
            (b/'usgs_all_day.geojson').write_text(json.dumps({'features':[evento('pager',mag=5.9,idade=60,alert='yellow')]}))
            self.assertEqual(ids(sismos.pauta(b, desde=9000)), ['alerta','pager'])  # PAGER amarelo conta mesmo abaixo de 6

    def test_pauta_america_do_sul_corte_5(self):
        chile=dict(evento('chile',mag=5.0), geometry={'coordinates':[-70.5,-23.6,107]})
        japao=dict(evento('japao',mag=5.4), geometry={'coordinates':[140.1,36.2,10]})
        self.assertTrue(sismos.relevante(chile)); self.assertFalse(sismos.relevante(japao))


if __name__=='__main__':
    unittest.main()
