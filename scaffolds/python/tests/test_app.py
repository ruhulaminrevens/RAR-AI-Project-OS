import unittest
from app import greet


class AppTest(unittest.TestCase):
    def test_greet(self):
        self.assertEqual(greet('RAR'), 'Hello, RAR!')
