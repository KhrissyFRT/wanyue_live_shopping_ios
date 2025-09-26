import pathlib
import sys
import unittest

sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))

from redeploy.models import PricingCycle, PricingOption, UserRole
from redeploy.platform import RedeployPlatform


class RedeployPlatformTests(unittest.TestCase):
    def setUp(self) -> None:
        self.platform = RedeployPlatform()
        self.platform.seed_topics()
        self.instructor = self.platform.register_user("Prof. Elena Rivera", UserRole.INSTRUCTOR)
        self.learner = self.platform.register_user("Morgan Wu", UserRole.LEARNER)

    def _create_sample_course(self) -> int:
        pricing = [
            PricingOption("One-time", 120.0, PricingCycle.ONE_TIME),
            PricingOption("Monthly", 25.0, PricingCycle.MONTHLY),
            PricingOption("MasterTrack", 3200.0, PricingCycle.MASTERTRACK),
            PricingOption("Business", 360.0, PricingCycle.BUSINESS, min_users=2, max_users=20),
        ]
        course = self.platform.create_course(
            title="Strategic Leadership Masterclass",
            description="Enterprise-ready leadership curriculum with accredited certificate.",
            topic_path=["Business", "Leadership"],
            instructor_id=self.instructor.id,
            pricing_options=pricing,
            accredited=True,
            materials=["leadership-playbook.pdf"],
            tags=["leadership", "strategy"],
            max_participants=1000,
        )
        return course.id

    def test_topic_hierarchy_and_course_configuration(self) -> None:
        course_id = self._create_sample_course()
        course = self.platform.get_course(course_id)

        self.assertEqual(course.topic_path, ["Business", "Leadership"])
        self.assertTrue(any(option.cycle is PricingCycle.MASTERTRACK for option in course.pricing_options))
        self.assertIn("leadership-playbook.pdf", course.materials)
        self.assertIn(self.instructor.id, self.platform.get_user(self.instructor.id).created_courses)

    def test_enrollment_and_accreditation_flow(self) -> None:
        course_id = self._create_sample_course()
        self.platform.deposit(self.learner.id, 150.0)
        enrollment = self.platform.enroll(self.learner.id, course_id, pricing_label="One-time")

        self.assertEqual(enrollment.course_id, course_id)
        self.assertAlmostEqual(self.platform.get_user(self.learner.id).wallet.balance, 30.0)
        self.platform.mark_course_completed(self.learner.id, course_id)
        self.assertIn(course_id, self.platform.get_user(self.learner.id).certificates)

    def test_live_chat_requires_enrollment(self) -> None:
        course_id = self._create_sample_course()
        self.platform.deposit(self.learner.id, 150.0)
        self.platform.enroll(self.learner.id, course_id, pricing_label="One-time")

        message = self.platform.post_chat_message(course_id, self.learner.id, "Ready for the live session!")
        self.assertEqual(message.user_id, self.learner.id)

        outsider = self.platform.register_user("Alex Outsider", UserRole.LEARNER)
        with self.assertRaises(PermissionError):
            self.platform.post_chat_message(course_id, outsider.id, "Hello world")

    def test_job_board_and_dashboard_metrics(self) -> None:
        course_id = self._create_sample_course()
        self.platform.deposit(self.learner.id, 200.0)
        self.platform.enroll(self.learner.id, course_id, pricing_label="One-time")
        self.platform.create_job_posting(
            title="Director of Learning", company="Redeploy", url="https://redeploy.jobs/director", description="Lead enterprise programs."
        )

        metrics = self.platform.dashboard_metrics()
        self.assertGreaterEqual(metrics.total_learners, 1)
        self.assertEqual(metrics.active_courses, 1)
        self.assertEqual(metrics.accredited_courses, 1)
        self.assertAlmostEqual(metrics.total_revenue, 120.0)
        self.assertEqual(metrics.job_postings, 1)
        self.assertEqual(metrics.certificates_awarded, 0)


if __name__ == "__main__":
    unittest.main()
