#!/usr/bin/env python3
"""Check the SDK firmware test without requiring an SDK or LLVM on the host."""
# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


loader = runpy.run_path(str(Path(__file__).resolve().parents[2] / "tools/check_blob.py"))["loader"]
FW_1440 = "     3fd:       cmpl    $0x14400000, %r14d    # imm = 0x14400000\n"
FW_1442 = "     40a:\tcmpl\t$0x14420000, %r14d\n"


class LoaderFirmwareTest(unittest.TestCase):
    def check(self, listing):
        with patch("subprocess.run") as dump:
            dump.return_value.stdout = listing
            loader("test.elf")
            self.assertIn("--disassemble-symbols=__kernel_init", dump.call_args.args[0])

    def test_both_versions(self):
        self.check(FW_1440 + FW_1442)

    def test_missing_tool(self):
        with patch("subprocess.run", side_effect=FileNotFoundError("llvm-objdump")):
            with self.assertRaisesRegex(SystemExit, "cannot inspect SDK startup code"):
                loader("test.elf")

    def test_missing_firmware(self):
        for listing, missing in [(FW_1440, "14.42"), (FW_1442, "14.40"), ("", "14.40, 14.42")]:
            with self.subTest(missing=missing):
                with self.assertRaises(SystemExit) as error:
                    self.check(listing)
                self.assertIn(missing, str(error.exception))

    def test_unrelated_constants(self):
        with self.assertRaisesRegex(SystemExit, r"14\.42"):
            self.check(FW_1440 + "411: movl $0x14420000, %eax\n412: cmpl $0x14220000, %eax # 0x14420000\n")


if __name__ == "__main__":
    unittest.main()
