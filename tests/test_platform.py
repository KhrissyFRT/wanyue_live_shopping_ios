import unittest
from redeploy.platform import RedeployPlatform

class PlatformTests(unittest.TestCase):
    def setUp(self) -> None:
        self.platform = RedeployPlatform()
        self.topic = self.platform.create_topic("Business", ["Management"])
        self.course = self.platform.create_course(
            title="Leadership 101",
            topic=self.topic,
            price=100.0,
            accredited=True,
            instructor="Dr. Smith"
        )
        self.user = self.platform.register_user("Alice")

    def test_deposit_and_enroll(self):
        self.platform.deposit(self.user.id, 150.0)
        self.platform.enroll(self.user.id, self.course.id)
        user_courses = self.platform.user_courses(self.user.id)
        self.assertEqual(len(user_courses), 1)
        self.assertEqual(user_courses[0].title, "Leadership 101")
        self.assertAlmostEqual(self.user.wallet.balance, 50.0)

    def test_insufficient_funds(self):
        with self.assertRaises(ValueError):
            self.platform.enroll(self.user.id, self.course.id)

if __name__ == "__main__":
    unittest.main()
