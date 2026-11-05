# SPDX-License-Identifier: Apache-2.0
import copy
import importlib.util
from pathlib import Path
import unittest
spec = importlib.util.spec_from_file_location('simulator_evidence', Path(__file__).parents[2]/'tools/simulator/simulator_evidence.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


class SimulatorEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.app = Path('/isolated/ArtLab.app')
        self.result = dict(state='completed', run_id='unique-run', bundle=str(self.app),
                           return_code=0, probe_pass=True, page_size=16384,
                           options=['-Xint', '-Xusejit:false', '-Xuseprofiledjit:false', '-Xgc:SS',
                                    '-Xnoimage-dex2oat', '-Xcheck:jni',
                                    '-Djava.class.path='+str(self.app/'E0Probe.dex'),
                                    '-Djava.library.path='+str(self.app/'Frameworks')],
                           loaded_images=[str(self.app/'Frameworks'/n) for n in m.LIBRARIES])
        self.log = ('ART_APPLE_VM_CREATE_OK\n'
                    'E0_CONFIG image_less=true jit=false xint=true gc=SS read_barrier=false base=0x7000000000\n'
                    'E0_GC_OBSERVATION before=0x70040a5d10 after=0x700c004190 count=0->1\n'
                    'E0_PROBE_PASS mode=high\nART_APPLE_PROBE_EMBEDDED_PASS\n')

    def assess(self, **kwargs):
        args = dict(result=self.result, log=self.log, run_id='unique-run', installed=self.app, timed_out=False)
        args.update(kwargs)
        return m.assess(**args)

    def test_full_receipt(self):
        self.assertTrue(self.assess()['pass'])

    def test_marker_alone_never_passes(self):
        self.assertFalse(self.assess(result={})['pass'])
        self.assertFalse(self.assess(log='E0_PROBE_PASS mode=high')['pass'])

    def test_timeout_or_wrong_run(self):
        self.assertFalse(self.assess(timed_out=True)['pass'])
        self.assertFalse(self.assess(run_id='stale-run')['pass'])

    def test_no_gc_or_low_heap(self):
        for old,new in [('count=0->1','count=1->1'), ('after=0x700c004190','after=0x70040a5d10'),
                        ('base=0x7000000000','base=0x10000000')]:
            self.assertFalse(self.assess(log=self.log.replace(old,new))['pass'])

    def test_missing_duplicate_or_external_library(self):
        for change in ('missing','duplicate','external'):
            result=copy.deepcopy(self.result)
            if change=='missing':result['loaded_images'].pop()
            if change=='duplicate':result['loaded_images'].append(result['loaded_images'][0])
            if change=='external':result['loaded_images'][0]='/other/libart.dylib'
            self.assertFalse(self.assess(result=result)['pass'])

    def test_configuration_or_vm_failure(self):
        for key,value in [('return_code',1),('probe_pass',False),('page_size',4096),
                          ('options',[]),('bundle','/other/ArtLab.app'),('state','started')]:
            result=copy.deepcopy(self.result);result[key]=value
            self.assertFalse(self.assess(result=result)['pass'])

    def test_shared_dex_only(self):
        result=copy.deepcopy(self.result)
        result['options']=[v.replace('E0Probe.dex','smaller.dex') for v in result['options']]
        self.assertFalse(self.assess(result=result)['pass'])

    def test_destroy_is_required(self):
        self.assertFalse(self.assess(log=self.log.replace('ART_APPLE_PROBE_EMBEDDED_PASS',''))['pass'])
