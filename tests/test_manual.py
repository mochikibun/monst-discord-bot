import unittest, tempfile, json, os
from pathlib import Path
from unittest.mock import patch
from datetime import datetime
import bot

class Manual(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/'seen.json'
        self.original = json.dumps({'last_campaign_morning':'2026-12-21','deliveries':{k+':2026-12-21':{'complete':True} for k in ['daily','weekly']}})
        self.path.write_text(self.original)
        self.enterContext(patch.object(bot, 'STATE', self.path))
        self.enterContext(patch.object(bot, 'gather',return_value=[]))
        self.enterContext(patch.object(bot.time, 'sleep'))
        self.enterContext(patch.object(bot, 'datetime')).now.return_value=datetime(2026,12,21,4,45,tzinfo=bot.JST)
        self.cal=self.enterContext(patch.object(bot,'calendar_info',return_value=None))
        self.send=self.enterContext(patch.object(bot,'send'))
        self.save=self.enterContext(patch.object(bot,'save_state'))
        self.enterContext(patch.dict(os.environ,{'DISCORD_WEBHOOK_URL':'dummy'}))

    def test_repeat(self):
        for mode,label in [('test_daily','朝刊'),('test_weekly','週間')]:
            os.environ['MODE']=mode
            self.send.reset_mock()
            bot.main()
            bot.main()
            self.assertEqual(self.send.call_count,2)
            self.assertEqual(self.cal.call_args.args[2],mode=='test_weekly')
            for call in self.send.call_args_list:
                self.assertIn('テスト投稿｜'+label,call.args[1])
                self.assertIn('週間スケジュール' if mode=='test_weekly' else 'キャンペーン一覧',call.args[1])
        self.save.assert_not_called()
        self.assertEqual(self.path.read_text(),self.original)

    def test_failure_and_chunks(self):
        os.environ['MODE']='test_weekly'
        self.send.side_effect=[None, RuntimeError('failed')]
        with patch.object(bot,'render',return_value=['x'*1800,'y']),self.assertRaises(RuntimeError):
            bot.main()
        self.assertIn('2/2',self.send.call_args.args[1])
        self.save.assert_not_called()

    def test_normal(self):
        for mode in ('weekly','morning','check'):
            os.environ['MODE']=mode
            bot.main()
        self.send.assert_not_called()
