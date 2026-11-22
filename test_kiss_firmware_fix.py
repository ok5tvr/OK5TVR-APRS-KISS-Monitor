"""Check shipped overlay integrity using the firmware's documented header format."""
import hashlib
import json
from pathlib import Path
import struct
import unittest
import zlib

ROOT = Path(__file__).resolve().parent / 'firmware/kiss-bbs-fix'

class KissFirmwarePackageTests(unittest.TestCase):
    def test_overlay_integrity_and_compatibility(self):
        builds = json.loads((ROOT / 'manifest.json').read_text())['builds']
        self.assertEqual({b['firmware'] for b in builds}, {'v6.3.0', 'v7.0.0'})
        for build in builds:
            with self.subTest(firmware=build['firmware']):
                data = (ROOT / build['path']).read_bytes()
                h = struct.unpack('<4sHBBIIHH16s16sIIHH', data[:64])
                magic, header_version, abi, api, size, crc, entry, flags, name, version, vma, caps, assets, asset_crc = h
                self.assertEqual(magic, b'FAP1')
                self.assertEqual(api, 3)
                self.assertEqual(vma, 0x20000280)
                self.assertEqual(name.rstrip(b'\0'), b'KISS BBS')
                self.assertGreater(size, 0)
                self.assertLessEqual(size, 4096)
                self.assertLess(entry, size)
                self.assertEqual(len(data), 64 + size + assets)
                self.assertEqual(zlib.crc32(data[64:64+size]) & 0xffffffff, crc)
                self.assertEqual(zlib.crc32(data[64+size:]) & 0xffff, asset_crc)
                self.assertEqual(hashlib.sha256(data).hexdigest(), build['sha256'])

if __name__ == '__main__':
    unittest.main()
