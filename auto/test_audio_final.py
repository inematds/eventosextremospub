"""Áudio do arquivo que vai ao ar (22/12/2026): volume, pico, fim da fala e arquivo com defeito. Sem rede e sem render real.
python3 -m unittest auto.test_audio_final   (ou: cd auto && python3 -m unittest test_audio_final)"""
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'motor'))
import audio_final as af  # noqa: E402

FF = ['ffmpeg', '-v', 'error', '-y']


def ff(*a):
    subprocess.run([*FF, *map(str, a)], check=True, capture_output=True)


def video(saida, audio, dur=8):
    ff('-f', 'lavfi', '-i', f'testsrc=size=160x284:rate=15:duration={dur}', '-f', 'lavfi', '-i', audio, '-shortest',
       '-c:v', 'libx264', '-preset', 'ultrafast', '-c:a', 'aac', '-b:a', '192k', saida)


def nivel(arq, ini, fim, hz):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(arq), '-af',
                        f'atrim={ini}:{fim},bandpass=f={hz}:width_type=h:w=80,volumedetect', '-f', 'null', '-'],
                       capture_output=True, text=True)
    return float(re.search(r'mean_volume: (-?[\d.]+) dB', r.stderr).group(1))


def portao(arq, *a):
    return subprocess.run([sys.executable, str(RAIZ / 'motor/audio_final.py'), str(arq), *a], capture_output=True, text=True)


class Audio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        t = cls.t = Path(cls.tmp.name)
        ff('-f', 'lavfi', '-i', 'testsrc=size=160x284:rate=15:duration=9', '-c:v', 'libx264', '-preset', 'ultrafast', t / 'mapa.mp4')
        ff('-f', 'lavfi', '-i', 'sine=frequency=440:duration=8,volume=-8dB', t / 'narracao.wav')
        # voz como a do narrador local: volume perto de -17 LUFS com estalos curtos em 0 dB (o caso de 22 e 23/12/2026)
        ff('-f', 'lavfi', '-i', "aevalsrc='sin(2*PI*440*t)*if(lt(mod(t,1),0.05),1,0.12)':s=48000:d=8", t / 'narracao-picos.wav')
        ff('-f', 'lavfi', '-i', 'sine=frequency=3000:duration=5,volume=-3dB', t / 'trilha.mp3')
        (t / 'bin').mkdir()
        (t / 'bin/node').write_text('#!/bin/sh\ncp "$MAPA_TESTE" "$3"\n')   # no lugar do render do mapa
        (t / 'bin/node').chmod(0o755)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def montar(self, motor, voz='narracao'):
        e = self.t / f'ed-{motor}-{voz}'
        e.mkdir()
        (e / 'narracao.wav').write_bytes((self.t / f'{voz}.wav').read_bytes())
        env = {**os.environ, 'PATH': f"{self.t / 'bin'}:{os.environ['PATH']}", 'MAPA_TESTE': str(self.t / 'mapa.mp4'),
               'MUSICA': str(self.t / 'trilha.mp3'), 'RENDER_FILA_DONO': 'teste'}
        r = subprocess.run(['bash', str(RAIZ / motor / 'montar.sh'), str(e)], env=env, capture_output=True, text=True)
        return r, e / 'video.mp4'

    def test_os_tres_motores_saem_no_padrao_e_sem_apagar_o_fim_da_fala(self):
        motores = ['motor', 'motor-sismo', 'motor-sul']
        with ThreadPoolExecutor(3) as p:
            for m, (r, v) in zip(motores, p.map(self.montar, motores)):
                with self.subTest(m):
                    self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                    self.assertTrue(af.dentro(af.medir(v)), r.stdout)
                    self.assertLess(abs(nivel(v, 7.2, 7.8, 440) - nivel(v, 3, 3.6, 440)), 2)      # fala inteira até o fim
                    self.assertLess(nivel(v, 7.6, 7.9, 3000), nivel(v, 3, 3.6, 3000) - 6)          # a trilha é que some

    def test_voz_baixa_com_picos_chega_ao_padrao_nos_tres_motores(self):
        m = af.medir(self.t / 'narracao-picos.wav')
        self.assertLess(float(m['input_i']), -16)          # o caso só vale se a voz for baixa e já estiver no teto de pico
        self.assertGreater(float(m['input_tp']), -0.5)
        for motor in ('motor', 'motor-sismo', 'motor-sul'):
            with self.subTest(motor):
                r, v = self.montar(motor, 'narracao-picos')
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertTrue(af.dentro(af.medir(v)), r.stdout)

    def test_limitador_da_mixagem_nao_devolve_o_pico(self):
        for motor in ('motor', 'motor-sismo', 'motor-sul'):
            for arq in ('montar.sh', 'compor_avatar.sh'):
                with self.subTest(f'{motor}/{arq}'):       # sem level=false o alimiter sobe tudo de volta a 0 dB
                    self.assertEqual((RAIZ / motor / arq).read_text().count('alimiter=limit=0.89:level=false:latency=true[a]'), 1)

    def test_correcao_nao_atrasa_nem_corta_o_fim_do_som(self):
        """O limitador olha 5 ms à frente: sem latency=true ele atrasa tudo e perde os 5 ms finais (achado pelo revisor, 26/12/2026)."""
        som = self.t / 'estalo.wav'                              # estalo em 1 s e som só nos últimos 5 ms de 2 s
        ff('-f', 'lavfi', '-i', "aevalsrc='if(between(t,1,1.0005),0.9,if(gte(t,1.995),0.5*sin(2*PI*1000*t),0))':s=48000:d=2", som)
        for nome, filtro in self.limitadores():
            with self.subTest(nome):
                r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(som), '-af', filtro, '-ac', '1', '-ar', '48000', '-f', 's16le', '-'],
                                   capture_output=True, check=True)
                b = memoryview(r.stdout).cast('h')
                pico = max(range(40000, 60000), key=lambda i: abs(b[i]))
                self.assertLess(abs(pico - 48000), 48, 'atraso acima de 1 ms')
                self.assertGreater(max(abs(x) for x in b[95760:96000]), 8000, 'os últimos 5 ms sumiram')

    def limitadores(self):
        """Os filtros de verdade: o da correção (capturado de corrigir) e o de cada montagem."""
        visto, original = [], af.rodar
        af.rodar = lambda cmd, *a: visto.append(cmd[cmd.index('-af') + 1])
        try:
            af.corrigir('x.mp4', 0.0, -1.5, 'y.mp4')
        finally:
            af.rodar = original
        yield 'corrigir', visto[0]
        for motor in ('motor', 'motor-sismo', 'motor-sul'):
            for arq in ('montar.sh', 'compor_avatar.sh'):
                yield f'{motor}/{arq}', re.search(r'(alimiter=[^\[]+)\[a\]', (RAIZ / motor / arq).read_text()).group(1)

    def test_corrige_pico_estourado_sem_tocar_no_video(self):
        v = self.t / 'alto.mp4'
        video(v, 'sine=frequency=500:duration=8,volume=30dB')
        def quadros():
            return subprocess.run(['ffmpeg', '-v', 'error', '-i', str(v), '-map', '0:v', '-c', 'copy', '-f', 'md5', '-'],
                                  capture_output=True, text=True).stdout
        antes = quadros()
        bruto = hashlib.md5(v.read_bytes()).hexdigest()
        self.assertEqual(portao(v, '--so-medir').returncode, 3)
        self.assertEqual(hashlib.md5(v.read_bytes()).hexdigest(), bruto)       # só medir não muda o arquivo
        r = portao(v)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('áudio corrigido', r.stdout)
        self.assertTrue(af.dentro(af.medir(v)))
        self.assertEqual(quadros(), antes)
        self.assertIn('áudio ok', portao(v).stdout)                            # segunda vez: nada a fazer

    def test_defeito_reprova(self):
        ok = self.t / 'ok.mp4'
        video(ok, 'sine=frequency=500:duration=8,volume=-6dB')
        b = bytearray(ok.read_bytes())
        i = b.index(b'mdat') + 4 + len(b) // 4
        b[i:i + len(b) // 3] = b'\xff' * (len(b) // 3)
        ruim = self.t / 'ruim.mp4'
        ruim.write_bytes(b)
        # só a imagem estragada: o som passa na medição, o arquivo não pode passar
        so_som, imagem = self.t / 'so-som.mp4', self.t / 'imagem-ruim.mp4'
        ff('-i', ok, '-vn', '-c', 'copy', so_som)
        q = bytearray(ok.read_bytes())
        pos = [int(l.split(',')[0]) for l in subprocess.run(
            ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'packet=pos', '-of', 'csv=p=0', str(ok)],
            capture_output=True, text=True).stdout.splitlines() if l.strip(',').isdigit()]
        for i in pos[len(pos) // 3:len(pos) // 3 + 6]:           # estraga por dentro 6 quadros, sem tocar no som
            q[i + 12:i + 60] = b'\xa5' * 48
        imagem.write_bytes(q)
        self.assertGreater(float(af.medir(imagem)['input_i']), -60)
        mudo, sem = self.t / 'mudo.mp4', self.t / 'sem.mp4'
        video(mudo, 'anullsrc=r=48000:cl=stereo')
        ff('-i', ok, '-an', '-c', 'copy', sem)
        for arq in (ruim, mudo, sem, so_som, imagem):
            with self.subTest(arq.name):
                r = portao(arq)
                self.assertEqual(r.returncode, 3, r.stdout)
                self.assertIn('ERRO: áudio reprovado', r.stdout)
        self.assertEqual([p.name for p in self.t.glob('.*audio*')], [])       # não deixa sobra


if __name__ == '__main__':
    unittest.main()
