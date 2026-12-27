import unittest
import math
from league import M, serve, play, PLAYERS
from report import sign_test


class Tournament(unittest.TestCase):
    def test_starts(self):
        self.assertEqual(len(PLAYERS), 7)
        self.assertEqual(M.nkey, 1)
        for i in range(160):
            x, y, *_ = serve(i)
            self.assertLess(abs(y), 0.123)
            for center in (0.06388, 0.41612):
                self.assertGreater(math.hypot(x - center, y), 0.051)

    def test_punch(self):
        a = play((0, "Punch", "Follower"))
        self.assertEqual(a, play((0, "Punch", "Follower")))
        self.assertGreater(a[5], 0)
        self.assertFalse(a[-1])

    def test_sign(self):
        self.assertEqual(sign_test(0, 0), 1)
        self.assertEqual(sign_test(6, 0), 0.03125)
        self.assertEqual(sign_test(2, 2), 1)


if __name__ == "__main__":
    unittest.main()
