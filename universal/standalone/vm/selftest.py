"""Offline checks only. No VM, compiler or proof is simulated as a success."""
from pathlib import Path
from tempfile import TemporaryDirectory
import resource
import subprocess
import unittest

from preflight import G, budgets, blockers

HERE = Path(__file__).resolve().parent
INF = resource.RLIM_INFINITY


class Gates(unittest.TestCase):
    def test_sizes(self):
        self.assertFalse(blockers(56*G,0,INF,130*G,False))
        for n in (10,16,32):
            self.assertTrue(blockers(n*G,0,INF,130*G,False))
        self.assertTrue(blockers(60*G,0,INF,10*G,False))
        self.assertTrue(blockers(60*G,0,40*G,130*G,False))

    def test_swap_requires_explicit_choice_and_headroom(self):
        self.assertTrue(blockers(29*G,32*G,INF,130*G,False))
        self.assertFalse(blockers(29*G,32*G,INF,130*G,True))
        self.assertTrue(blockers(29*G,16*G,INF,130*G,True))
        self.assertTrue(blockers(10*G,80*G,INF,130*G,True))

    def test_ancestor_limits(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            (root/'child').mkdir()
            for prefix in ('memory','memory.swap'):
                (root/(prefix+'.max')).write_text(str(16*G))
                (root/(prefix+'.current')).write_text(str(4*G))
                (root/'child'/(prefix+'.max')).write_text('max')
            info = 'MemAvailable: 67108864 kB\nSwapFree: 33554432 kB'
            self.assertEqual(budgets(info,[root/'child',root],INF),(12*G,12*G,INF))

    def test_shell(self):
        for script in HERE.glob('*.sh'):
            subprocess.run(['bash','-n',script],check=True)

    def test_order_and_members(self):
        code = (HERE/'proof.sh').read_text()
        seal = 'seal() {'+code.split('seal() {',1)[1].split('\n}',1)[0]+'\n}'
        with TemporaryDirectory() as d:
            work = Path(d)
            (work/'build').mkdir()
            for p in ('a','b'):
                (work/p).mkdir()
                (work/p/'x').write_text(p)
            for p in ('listing','verified.mir'):
                (work/'build'/p).write_text(p)
            chain = work/'caches'
            chain.write_text('a\nb\n')
            def manifest():
                return subprocess.check_output(['bash','-euo','pipefail','-c',
                                                'proof=$PWD\n'+seal+'\nseal'],cwd=d)
            first = manifest()
            chain.write_text('b\na\n')
            self.assertNotEqual(first,manifest())
            chain.write_text('a\nb\n')
            (work/'a'/'added').touch()
            self.assertNotEqual(first,manifest())
            (work/'a'/'added').unlink()
            (work/'build'/'verified.mir').write_text('changed')
            self.assertNotEqual(first,manifest())


if __name__=='__main__':
    unittest.main()
