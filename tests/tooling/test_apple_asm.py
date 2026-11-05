# SPDX-License-Identifier: Apache-2.0
import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('apple_asm',Path(__file__).parents[2]/'tools/build/prepare_apple_asm.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class AsmTests(unittest.TestCase):
    def test_symbols_relocations_and_locals(self):
        src='''\n.globl art_entry
.hidden art_entry
.type art_entry,@function
art_entry:
.cfi_startproc
adrp x16, _ZN3art7Runtime9instance_E
ldr x16, [x16, :lo12:_ZN3art7Runtime9instance_E]
bl artHelper
b .Ldone
.Ldone:
ret
.cfi_endproc
.size art_entry, .-art_entry
'''
        out, symbols=m.convert(src)
        self.assertIn('_art_entry:',out)
        self.assertIn('.private_extern _art_entry',out)
        self.assertIn('__ZN3art7Runtime9instance_E@PAGE',out)
        self.assertIn('__ZN3art7Runtime9instance_E@PAGEOFF',out)
        self.assertIn('bl _artHelper',out)
        self.assertIn('b Ldone',out)
        self.assertNotIn('.type',out)
        self.assertIn('.cfi_startproc',out)
    def test_unhandled_elf_section_fails(self):
        with self.assertRaises(ValueError):m.convert('.section .text.foo\n')
