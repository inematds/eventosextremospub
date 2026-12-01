import argparse
from datetime import datetime
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sismos


def evento(eid='usnovo', mag=7, idade=60, **kw):
    return {'id': eid, 'properties': dict(time=(10000-idade)*1000, mag=mag, **kw)}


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


if __name__=='__main__':
    unittest.main()
