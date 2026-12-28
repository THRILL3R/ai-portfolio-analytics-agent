"""Short follow-ups reuse the previous question with a new portfolio or sector."""

import unittest

from portfolio_agent.follow_up import expand_follow_up

FUNDS = ["Summit Leaders Fund", "Harbor Income Fund", "Keystone Blend Portfolio"]
SECTORS = ["Technology", "Energy"]


def expand(question, previous):
    return expand_follow_up(question, previous, [FUNDS, SECTORS])


class TestFollowUp(unittest.TestCase):
    def test_another_portfolio_replaces_the_previous_one(self):
        self.assertEqual(expand("and for the Harbor Income Fund?", "What are the sector exposures for the Summit Leaders Fund?"),
                         "What are the sector exposures for the Harbor Income Fund?")

    def test_short_names_are_understood(self):
        self.assertEqual(expand("what about keystone blend?", "Show the holdings of the summit leaders fund"),
                         "Show the holdings of the Keystone Blend Portfolio")

    def test_a_sector_can_be_swapped(self):
        self.assertEqual(expand("How about Energy?", "Which securities are in the Technology sector?"),
                         "Which securities are in the Energy sector?")

    def test_a_complete_question_is_left_alone(self):
        previous = "What are the sector exposures for the Summit Leaders Fund?"
        for question in ("How many holdings does the Harbor Income Fund have?",
                         "and how many holdings does the Harbor Income Fund have?"):
            self.assertIsNone(expand(question, previous), question)

    def test_nothing_is_guessed(self):
        self.assertIsNone(expand("and for the Harbor Income Fund?", None))
        self.assertIsNone(expand("and for the Atlantis Fund?", "Exposure of the Summit Leaders Fund"))
        self.assertIsNone(expand("and for the Harbor Income Fund?", "How many portfolios are there?"))


if __name__ == "__main__":
    unittest.main()
