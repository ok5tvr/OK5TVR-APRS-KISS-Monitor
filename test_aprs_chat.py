"""Chat keeps APRS delivery semantics, persistence and exact SSID conversations."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from aprs_messages import MessageManager, message_info, ack_info
from test_messages import pack, DummyReader

ROOT = Path(__file__).resolve().parent

class ChatTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'messages.sqlite3'
        self.manager = MessageManager(self.path, 'OK5TVR-10')

    def tearDown(self):
        self.manager.close()
        self.temp.cleanup()

    def incoming(self, peer, text, ident):
        self.manager.receive(pack(peer, 'APRS', message_info('OK5TVR-10', text, ident)), True)

    def test_thread_read_is_local_bounded_and_persistent(self):
        self.incoming('OK1ABC-7', 'one', '001')
        first = self.manager.snapshot()['inbox'][0]['id']
        self.incoming('OK1ABC-7', 'two', '002')
        self.incoming('OK1ABC-9', 'other SSID', '003')
        result = self.manager.mark_conversation_read('ok1abc-7', first)
        self.assertEqual(result['marked'], 1)
        self.assertFalse(self.manager.ack_queue)
        snapshot = self.manager.snapshot(count=1)
        self.assertEqual(len(snapshot['inbox']), 1)
        self.assertEqual(len(snapshot['chat_messages']), 3)
        self.assertEqual(snapshot['unread'], 2)
        conv = {c['callsign']: c for c in snapshot['conversations']}
        self.assertEqual(conv['OK1ABC-7']['unread'], 1)
        self.assertEqual(conv['OK1ABC-9']['unread'], 1)
        self.manager.close()
        self.manager = MessageManager(self.path, 'OK5TVR-10')
        self.assertEqual(self.manager.snapshot()['unread'], 2)
        for bad in (True, 0, -1, '1', None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.manager.mark_conversation_read('OK1ABC-7', bad)

    def test_ack_updates_bubble_without_creating_chat_message_or_reordering(self):
        item = self.manager.compose('OK1ABC-7', 'hello', '')
        reader = DummyReader()
        self.manager.tx_tick(reader, True)
        self.manager.tx_written('msg:' + str(item['id']))
        self.assertEqual(self.manager.snapshot()['chat_messages'][0]['status'], 'waiting_ack')
        self.incoming('OK1ABC-7', 'reply', 'rx1')
        self.manager.receive(pack('OK1ABC-7', 'APRS', ack_info('OK5TVR-10', item['message_id'])), True)
        snapshot = self.manager.snapshot()
        self.assertEqual(len(snapshot['chat_messages']), 2)
        outgoing = next(m for m in snapshot['chat_messages'] if m['direction'] == 'out')
        self.assertEqual(outgoing['status'], 'ack')
        self.assertEqual(snapshot['conversations'][0]['preview'], 'reply')
        self.incoming('OK1ABC-7', 'reply', 'rx1')
        self.assertEqual(len(self.manager.snapshot()['chat_messages']), 2)

    @unittest.skipUnless(shutil.which('node'), 'Node.js unavailable')
    def test_web_chat_interactions(self):
        script = re.findall(r'<script>([\s\S]*?)</script>', (ROOT/'web_messages.html').read_text())[0]
        result = subprocess.run(['node', str(ROOT/'test_chat_ui.cjs')],
                                input=script, text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

if __name__ == '__main__':
    unittest.main()
