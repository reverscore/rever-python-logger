import threading
import time
import unittest

from rever_logger.logger import Logger


class TestLoggerLogIdThreadSafety(unittest.TestCase):
    def setUp(self):
        self.log = Logger('thread_safety', 'rever-python-logger')

    def test_two_threads_do_not_share_log_id(self):
        log = self.log
        results = {}
        barrier = threading.Barrier(2)

        def worker(name, log_id):
            barrier.wait()
            log.setLogId(log_id)
            time.sleep(0.02)
            results[name] = log.getLogId()

        threads = [
            threading.Thread(target=worker, args=['first', 'log-id-first']),
            threading.Thread(target=worker, args=['second', 'log-id-second']),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(results['first'], 'log-id-first')
        self.assertEqual(results['second'], 'log-id-second')

    def test_spawned_thread_does_not_inherit_log_id(self):
        self.log.setLogId('parent-id')
        seen = {}

        def worker():
            seen['log_id'] = self.log.getLogId()

        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()

        self.assertIsNone(seen['log_id'])
        self.assertEqual(self.log.getLogId(), 'parent-id')

    def test_propagated_log_id_is_visible_in_spawned_thread(self):
        self.log.setLogId('parent-id')
        propagated_log_id = self.log.getLogId()
        seen = {}

        def worker():
            self.log.setLogId(propagated_log_id)
            seen['log_id'] = self.log.getLogId()

        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()

        self.assertEqual(seen['log_id'], 'parent-id')

    def test_build_extra_uses_calling_thread_log_id(self):
        seen = {}

        def worker():
            self.log.setLogId('thread-id')
            seen['extra'] = self.log.buildExtra({'key': 'value'})

        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()

        self.log.setLogId('main-id')

        self.assertEqual(seen['extra']['logId'], 'thread-id')
        self.assertEqual(self.log.buildExtra({})['logId'], 'main-id')
